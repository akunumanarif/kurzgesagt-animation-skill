#!/usr/bin/env python3
"""Step 0: tighten VO pauses, loudnorm to -14 LUFS, write audio/vo_clean.wav + timing.json.

- silencedetect (noise -38dB, d=0.25) on the raw VO
- every pause -> max GAP s, except the pause after "Sampai akhirnya..." and
  after "berakhir di sini" (kept at LONG_GAP s)
- no pitch/speed change: only cuts inside silence, with tiny fades
- trailing silence removed: audio ends right after the final "Cahaya ini..."
"""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAP, LONG_GAP, TAIL = 0.32, 0.70, 0.12

# Per-episode config. Silence indices are 1-based, in order, verified against a
# transcript / ElevenLabs alignment of the raw take.
#   usage: 00_clean_vo.py [episode]   (default: cahaya)
EPISODES = {
    "cahaya": dict(
        raw=ROOT / "audio" / "vo_raw.mp3", out_dir=ROOT / "audio", timing=ROOT / "timing.json",
        n_inner=18,
        sentence_end_gaps=[1, 3, 6, 8, 10, 12, 13, 15],   # pause after sentences 1..8
        long_gaps={9, 15},                                 # after "Sampai akhirnya", "berakhir di sini"
    ),
    "nguap": dict(
        raw=ROOT / "audio" / "vo_nguap" / "vo_pratama.mp3", out_dir=ROOT / "audio" / "vo_nguap",
        timing=ROOT / "audio" / "vo_nguap" / "timing.json",
        n_inner=14,
        # shot ends: "selesai." | "bisa ikutan." | "ngelakuin." | "empati." | "pemiliknya." | (end)
        sentence_end_gaps=[1, 5, 8, 11, 12],
        long_gaps={1, 4},                                  # hook beat, and 'kata "nguap" aja…' beat
    ),
}
EP = sys.argv[1] if len(sys.argv) > 1 else "cahaya"
CFG = EPISODES[EP]
RAW, OUT = CFG["raw"], CFG["out_dir"] / "vo_clean.wav"
SENTENCE_END_GAPS, LONG_GAPS = CFG["sentence_end_gaps"], CFG["long_gaps"]


def silences(path):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af",
                          "silencedetect=noise=-38dB:d=0.25", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    return list(zip(st, en))


def duration(path):
    return float(subprocess.check_output(["ffprobe", "-v", "0", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(path)]))


def main():
    sil = silences(RAW)
    dur = duration(RAW)
    # last silence is the trailing one after the final line -> becomes the end
    *inner, last = sil
    assert len(inner) == CFG["n_inner"], f"expected {CFG['n_inner']} inner pauses, got {len(inner)}: {inner}"
    end_raw = last[0] + TAIL

    # keep-segments in raw time; record mapping raw->clean
    segs, cur = [], 0.0
    for i, (s, e) in enumerate(inner, start=1):
        target = LONG_GAP if i in LONG_GAPS else GAP
        d = e - s
        if d <= target:
            continue
        segs.append((cur, s + target / 2))
        cur = e - target / 2
    segs.append((cur, end_raw))

    def to_clean(t):
        acc = 0.0
        for a, b in segs:
            if t <= b:
                return acc + max(0.0, t - a)
            acc += b - a
        return acc

    parts, labels = [], []
    for k, (a, b) in enumerate(segs):
        parts.append(f"[0:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d=0.008,afade=t=out:st={b - a - 0.008:.4f}:d=0.008[s{k}]")
        labels.append(f"[s{k}]")
    fc = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(segs)}:v=0:a=1[cat]"

    tmp = OUT.with_name("_vo_cut.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(RAW), "-filter_complex", fc,
                    "-map", "[cat]", "-ar", "44100", "-ac", "1", str(tmp)], check=True)

    # two-pass loudnorm
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(tmp), "-af",
                        "loudnorm=I=-14:TP=-1:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:"
          f"offset={j['target_offset']}:linear=false")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af", "acompressor=threshold=-24dB:ratio=3:attack=5:release=80:makeup=4," + ln + ",aresample=44100",
                    "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(OUT)], check=True)
    tmp.unlink()

    # sentence timing (clean time); a shot boundary sits in the middle of each pause
    total = duration(OUT)
    bounds = [0.0]
    for g in SENTENCE_END_GAPS:
        s, e = inner[g - 1]
        bounds.append(round((to_clean(s) + to_clean(e)) / 2, 3))
    bounds.append(round(total, 3))
    timing = [{"shot": i + 1, "start": bounds[i], "end": bounds[i + 1]} for i in range(len(bounds) - 1)]
    CFG["timing"].write_text(json.dumps(timing, indent=1))
    json.dump({"segments_raw": segs}, open(CFG["out_dir"] / "cutmap.json", "w"), indent=1)
    print(f"raw {dur:.2f}s -> clean {total:.2f}s")
    for t in timing:
        print(t)


if __name__ == "__main__":
    main()
