#!/usr/bin/env python3
"""Step 0 - voice-over -> audio/vo_clean.wav (48 kHz mono, loudnorm) + audio/words.json + audio/runs.json.

audio/naskah.txt = the script, ONE LINE PER SPEECH RUN (a phrase said in one breath, between pauses).
Blank lines and lines starting with '#' are ignored.

  .venv/bin/python <ep>/scripts/00_vo.py tts        # generate with ElevenLabs (needs .env at project root)
  .venv/bin/python <ep>/scripts/00_vo.py supplied   # use the user's file audio/vo_raw.(mp3|wav|m4a)

tts:      ElevenLabs /with-timestamps -> exact word times from the character alignment (no whisper needed).
          Pauses longer than MAX_GAP are tightened (cut inside silence only, never change pitch/speed).
supplied: VO kept AS RECORDED (never edit the user's take). silencedetect finds the speech runs; their count must
          equal the number of naskah lines; words inside a run are spread by syllable weight
          (whisper word times drift ~0.3 s, the run edges from silencedetect are exact).
          On a count mismatch the runs are printed (plus a whisper transcript if whisper-cli is installed)
          so you can re-split the naskah lines or tune --noise/--d.
options: --noise -38dB  --d 0.2  --max-gap 0.35  --no-tighten
"""
import json, os, re, sys, base64, shutil, subprocess, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # <episode>/
PROJ = ROOT.parent
A = ROOT / 'audio'
A.mkdir(exist_ok=True)
SR = 48000


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


MODE = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else 'supplied'
NOISE = arg('--noise', '-38dB')
MIN_SIL = float(arg('--d', '0.2'))
MAX_GAP = float(arg('--max-gap', '0.35'))
TIGHTEN = '--no-tighten' not in sys.argv and MODE == 'tts'


# ------------------------------------------------------------------ helpers
def lines():
    p = A / 'naskah.txt'
    assert p.exists(), f'write the script to {p} (one line per speech run)'
    return [l.strip() for l in p.read_text().splitlines() if l.strip() and not l.strip().startswith('#')]


def env():
    e = dict(os.environ)
    for p in (PROJ / '.env', ROOT / '.env'):
        if p.exists():
            for l in p.read_text().splitlines():
                l = l.strip()
                if l and not l.startswith(('#', ';')) and '=' in l:
                    k, v = l.split('=', 1)
                    e.setdefault(k.strip(), v.strip().strip('"\''))
    return e


def duration(path):
    return float(subprocess.check_output(['ffprobe', '-v', '0', '-show_entries', 'format=duration', '-of',
                                          'csv=p=0', str(path)]))


def silences(path):
    err = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(path), '-af',
                          f'silencedetect=noise={NOISE}:d={MIN_SIL}', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', err)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]
    return list(zip(st, en))


def speech_runs(path):
    dur = duration(path)
    runs, t = [], 0.0
    for a, b in silences(path):
        if a - t > 0.05:
            runs.append((max(0.0, t), a))
        t = b
    if dur - t > 0.05:
        runs.append((t, dur))
    return runs


def syl(w):
    w = w.lower()
    if re.fullmatch(r'[\d.,]+', w.strip('.,!?…"\'')):
        return max(2, 2 * len(re.sub(r'\D', '', w)))      # numbers are said long ("dua ribu dua puluh")
    return max(1, len(re.findall(r'[aiueo]+', w)))


def spread(a, b, ws):
    out, tot, x = [], sum(syl(w) for w in ws), a
    for w in ws:
        d = (b - a) * syl(w) / tot
        out.append(dict(w=w, s=round(x, 3), e=round(x + d, 3)))
        x += d
    return out


def loudnorm(src, dst):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11',
                    '-ar', str(SR), '-ac', '1', str(dst)], check=True)


# ------------------------------------------------------------------ tts
def tts():
    e = env()
    key, voice = e.get('ELEVENLABS_API_KEY'), e.get('ELEVENLABS_VOICE_ID')
    assert key and voice, 'set ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID in <project>/.env'
    model = e.get('ELEVENLABS_MODEL_ID', 'eleven_multilingual_v2')
    fmt = e.get('ELEVENLABS_OUTPUT_FORMAT', 'mp3_44100_128')
    text = '\n'.join(lines())
    body = dict(text=text, model_id=model,
                voice_settings=dict(stability=0.45, similarity_boost=0.8, style=0.25, use_speaker_boost=True))
    if e.get('ELEVENLABS_LANGUAGE_CODE') and model != 'eleven_multilingual_v2':
        body['language_code'] = e['ELEVENLABS_LANGUAGE_CODE']
    url = f'https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps?output_format={fmt}'
    req = urllib.request.Request(url, json.dumps(body).encode(), {'xi-api-key': key, 'Content-Type': 'application/json'})
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=300).read())
    except urllib.error.HTTPError as ex:
        raise SystemExit(f'ElevenLabs {ex.code}: {ex.read().decode()[:400]}')
    (A / 'vo_raw.mp3').write_bytes(base64.b64decode(r['audio_base64']))
    al = r.get('alignment') or r['normalized_alignment']
    (A / 'alignment.json').write_text(json.dumps(al, ensure_ascii=False))
    # characters -> words (start of first char, end of last char)
    words, cur = [], None
    for ch, s, en in zip(al['characters'], al['character_start_times_seconds'], al['character_end_times_seconds']):
        if ch.isspace():
            if cur:
                words.append(cur)
            cur = None
            continue
        if cur is None:
            cur = dict(w=ch, s=s, e=en)
        else:
            cur['w'] += ch
            cur['e'] = en
    if cur:
        words.append(cur)
    return words


def tighten(words, src, dst):
    """cut every pause longer than MAX_GAP down to MAX_GAP (cuts inside silence, 8 ms fades) and remap word times"""
    segs, cur = [], 0.0
    for s, e in silences(src):
        if e - s > MAX_GAP and s > 0.01:
            segs.append((cur, s + MAX_GAP / 2))
            cur = e - MAX_GAP / 2
    segs.append((cur, duration(src)))

    def remap(t):
        acc = 0.0
        for a, b in segs:
            if t <= b:
                return acc + max(0.0, t - a)
            acc += b - a
        return acc

    fc = ';'.join(f'[0:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,'
                  f'afade=t=out:st={max(0, b - a - 0.008):.4f}:d=0.008[s{k}]' for k, (a, b) in enumerate(segs))
    fc += ';' + ''.join(f'[s{k}]' for k in range(len(segs))) + f'concat=n={len(segs)}:v=0:a=1[o]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-filter_complex', fc, '-map', '[o]', str(dst)],
                   check=True)
    (A / 'cutmap.json').write_text(json.dumps(dict(segments_raw=segs), indent=1))
    return [dict(w=w['w'], s=round(remap(w['s']), 3), e=round(remap(w['e']), 3)) for w in words]


def runs_from_words(words, ls):
    runs, i = [], 0
    for l in ls:
        n = len(l.split())
        ws = words[i:i + n]
        assert ws, f'naskah has more words than the audio alignment (at "{l}")'
        runs.append(dict(s=ws[0]['s'], e=ws[-1]['e'], text=l))
        i += n
    assert i == len(words), f'alignment has {len(words)} words, naskah {i}: check punctuation/spacing'
    return runs


# ------------------------------------------------------------------ supplied
def whisper_hint(path):
    model = Path.home() / '.cache' / 'hyperframes' / 'whisper' / 'models' / 'ggml-medium.bin'
    if not shutil.which('whisper-cli') or not model.exists():
        return
    wav = A / '_w16k.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(path), '-ar', '16000', '-ac', '1', str(wav)], check=True)
    out = subprocess.run(['whisper-cli', '-m', str(model), '-l', 'id', '-f', str(wav), '-np'], capture_output=True,
                         text=True).stdout
    wav.unlink()
    print('--- whisper transcript (for re-splitting naskah lines) ---\n' + out)


def supplied():
    raw = next((p for p in (A / f'vo_raw.{x}' for x in ('mp3', 'wav', 'm4a', 'aac', 'flac')) if p.exists()), None)
    assert raw, f'put the voice-over at {A}/vo_raw.mp3 (or .wav/.m4a)'
    ls = lines()
    runs = speech_runs(raw)
    if len(runs) != len(ls):
        print(f'!! {len(runs)} speech runs but {len(ls)} naskah lines. Runs:')
        for k, (a, b) in enumerate(runs, 1):
            print(f'  {k:2d}  {a:6.2f}-{b:6.2f}  ({b - a:.2f}s)')
        whisper_hint(raw)
        raise SystemExit('re-split audio/naskah.txt so each line = one run (or change --noise / --d) and rerun')
    words = []
    for (a, b), l in zip(runs, ls):
        words += spread(a, b, l.split())
    return raw, words, [dict(s=a, e=b, text=l) for (a, b), l in zip(runs, ls)]


def main():
    if MODE == 'tts':
        words = tts()
        raw = A / 'vo_raw.mp3'
        src = raw
        if TIGHTEN:
            src = A / '_vo_tight.wav'
            words = tighten(words, raw, src)
        runs = runs_from_words(words, lines())
        loudnorm(src, A / 'vo_clean.wav')
        if src != raw:
            src.unlink()
    else:
        raw, words, runs = supplied()
        loudnorm(raw, A / 'vo_clean.wav')
    (A / 'words.json').write_text(json.dumps(words, indent=0, ensure_ascii=False))
    (A / 'runs.json').write_text(json.dumps(runs, indent=1, ensure_ascii=False))
    print(f'{MODE}: {len(words)} words, {len(runs)} runs, VO {duration(A / "vo_clean.wav"):.2f}s')
    for k, r in enumerate(runs, 1):
        print(f"  R({k:2d}) {r['s']:6.2f}-{r['e']:6.2f}  {r['text']}")


main()
