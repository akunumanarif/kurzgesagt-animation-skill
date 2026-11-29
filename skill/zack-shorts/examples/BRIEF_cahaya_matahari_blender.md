# Brief: YouTube Shorts "Cahaya Ini Lebih Tua dari Peradaban Manusia"

Brief ini untuk Claude Code. Tujuannya: membangun animasi 3D di **Blender (via Python / bpy)** untuk YouTube Shorts berdurasi ±27–37 detik, **infinite loop**, dengan gaya motion ala channel **Zack D. Films** (3D explainer stylized, kamera mulus, close-up dramatis, cross-section). Gaya saja yang ditiru; semua aset, karakter, dan desain dibuat orisinal.

Target: retensi viewer > 70%.

---

## 1. Spesifikasi output

| Item | Nilai |
|---|---|
| Resolusi | 1080 × 1920 (9:16) |
| FPS | 30 |
| Render engine | Eevee (Next) — Bloom/glow via compositor (Glare node) |
| Color management | AgX, look "Punchy" atau "Medium High Contrast" |
| Output render | PNG sequence per shot → dirakit dengan ffmpeg |
| Final | MP4 H.264, `-preset veryfast -crf 18`, AAC 192k, `-movflags +faststart` |
| Audio | `VO_Cahaya_Matahari_Pratama_v2.mp3` (mono, 44.1 kHz, 36,68 dtk) + musik ambient (opsional) |

---

## 2. Gaya visual (ala Zack D. Films)

- **Stylized semi-realistic**: bentuk bersih, material sederhana (Principled BSDF + emission), bukan fotorealistik berat.
- **Kamera selalu bergerak**: push-in, orbit pelan, atau tracking. Tidak ada frame statis > 1 detik.
- **Close-up & macro**: objek mengisi frame; kedalaman lewat Depth of Field (f-stop rendah).
- **Cross-section / cutaway**: Matahari diperlihatkan terbelah (setengah bola dengan lapisan inti, zona radiatif, zona konvektif).
- **Cut cepat**: ganti shot atau ganti angle tiap 1,5–3 detik.
- **Easing**: semua keyframe pakai Bezier dengan ease in/out; untuk impact pakai "Back" atau "Elastic" sedikit.
- **Pencahayaan**: satu key light kuat + rim light; sisanya dari emission objek (Matahari, foton).

### Palet
| Elemen | Warna |
|---|---|
| Inti Matahari | `#FFF4D6` → `#FFB347` → `#FF6A00` |
| Ruang angkasa | `#05060A` |
| Foton | inti `#FFFFFF`, glow `#FFE9A8` |
| Atmosfer Bumi | `#4FA8FF` |

### Foton (karakter utama)
- UV sphere kecil (radius 0.02 relatif terhadap scene), material Emission strength 30–50, warna `#FFE9A8`.
- Trail: Curve yang mengikuti path (Geometry Nodes atau curve dengan bevel + emission yang memudar).
- **Ukuran, warna, dan glow harus identik di semua shot.**

---

## 3. VO & sinkronisasi

Teks VO (urutan):
1. Cahaya ini butuh seratus ribu tahun buat sampai ke mata kamu.
2. Dia lahir di inti Matahari… lima belas juta derajat.
3. Tapi dia terjebak. Ditabrak, dipantulkan, diserap… triliunan kali.
4. Waktu manusia pertama kali bikin api… dia masih di dalam.
5. Sampai akhirnya… dia bebas.
6. Sekarang dia ngebut. Tiga ratus ribu kilometer per detik.
7. Cuma delapan menit ke Bumi.
8. Perjalanan seratus ribu tahun… berakhir di sini.
9. Dan sekarang, di dalam Matahari, satu cahaya baru lahir. Cahaya ini…

### Langkah 0 (wajib sebelum animasi): rapikan VO
VO saat ini 36,68 dtk dengan banyak jeda 0,6–1,3 dtk dan volume pelan (peak -11,6 dB, mean -33,4 dB).
1. Pangkas setiap jeda menjadi maks. ~0,4 dtk, kecuali jeda setelah "Sampai akhirnya…" dan "berakhir di sini" (sisakan ~0,7 dtk). Gunakan `silencedetect` (noise -38dB, d=0.25) lalu potong/rakit ulang dengan ffmpeg.
2. Normalisasi ke ~-14 LUFS, true peak -1 dB (`loudnorm=I=-14:TP=-1:LRA=11`).
3. Trim hening di akhir sehingga audio berhenti tepat setelah "Cahaya ini…".
4. Target hasil: ±27–28 dtk. Simpan sebagai `audio/vo_clean.wav`.
5. **Jangan ubah pitch atau speed suara.**

### Mapping kalimat → shot
Setelah VO bersih, deteksi ulang batas kalimat (silencedetect) dan cocokkan dengan 9 kalimat di atas. Satu kalimat = satu shot. Tulis hasilnya ke `timing.json`:
```json
[{"shot":1,"start":0.00,"end":2.40}, ...]
```
Semua durasi shot di bawah **mengikuti `timing.json`**, bukan angka perkiraan.

---

## 4. Shot list

> Perkiraan detik berdasarkan VO bersih ±27 dtk. Selalu override dengan `timing.json`.

### Shot 1 — Foton lahir (~0–2,5 dtk)
- **Scene**: cross-section Matahari, kamera sangat dekat ke inti. Plasma bergolak (noise texture animasi pada emission + displacement).
- **Aksi**: satu titik cahaya menyala dengan flash kecil (emission 0 → 80 → 40 dalam 8 frame).
- **Kamera**: slow push-in.
- **Teks**: **100.000 TAHUN**
- **SFX**: bass rumble + "ting" saat foton menyala.
- **⚠ Frame pertama shot ini = frame target loop (lihat bagian 6).**

### Shot 2 — Mantul-mantul (~2,5–5 dtk)
- **Aksi**: foton bergerak zig-zag acak; tiap tumbukan memunculkan partikel spark kecil (atom = bola kecil semi-transparan).
- **Kamera**: tracking mengikuti foton, sedikit shake saat tumbukan.
- **Teks**: **15.000.000°C**

### Shot 3 — Terjebak (~5–8,5 dtk)
- **Aksi**: zoom out besar; jalur zig-zag foton terlihat sebagai jaring/benang kusut bercahaya yang memenuhi zona radiatif.
- **Teknik**: generate random-walk path dengan Python (± 2000 titik), jadikan curve dengan emission; animasikan `bevel_factor_end` 0 → 1.
- **Kamera**: dolly out + orbit pelan.
- **Teks**: **TRILIUNAN TABRAKAN**

### Shot 4 — Waktu berlalu (~8,5–12 dtk)
- **Aksi**: foton masih memantul pelan di dalam Matahari. Di latar/overlay, siluet low-poly bergantian: api unggun → piramida → skyline kota modern (dissolve).
- **Teknik**: siluet berupa plane dengan material emission gelap / shadow, atau render terpisah lalu overlay di compositor.
- **SFX**: detak jam yang makin cepat.

### Shot 5 — Bebas (~12–14,5 dtk)
- **Aksi**: foton menembus permukaan Matahari (granulasi + flare), meledak keluar ke ruang hitam.
- **Kamera**: whip forward mengikuti foton; motion blur aktif.
- **SFX**: whoosh besar + drop musik.

### Shot 6 — Ngebut (~14,5–18 dtk)
- **Aksi**: foton melesat lurus; bintang memanjang (stretch scale bintang sesuai arah gerak). Merkurius dan Venus lewat di sisi kiri/kanan.
- **Kamera**: dikunci di belakang foton.
- **Teks**: **300.000 KM/DETIK**

### Shot 7 — Sampai di Bumi (~18–20,5 dtk)
- **Aksi**: Bumi membesar memenuhi frame, foton masuk atmosfer (rim biru via Fresnel + emission).
- **Kamera**: dive cepat.
- **Teks**: **8 MENIT**

### Shot 8 — Mata manusia (~20,5–23,5 dtk)
- **Aksi**: turun ke figur manusia stylized (orisinal, bukan karakter yang sudah ada) yang menatap langit malam; kamera masuk ke macro mata, foton masuk ke pupil.
- **Kamera**: slow motion, DOF sangat tipis.
- **Musik**: turun, hening sejenak.

### Shot 9 — Loop ke Matahari (~23,5–akhir)
- **Aksi**: kamera menembus pupil → hitam total → glow oranye muncul dari tengah → membesar menjadi plasma inti Matahari → foton baru menyala.
- **Teknik**: transisi lewat shot hitam 3–5 frame; bagian akhir shot ini **merender ulang scene shot 1** dengan kamera di posisi frame 1 shot 1.

---

## 5. Teks on-screen
- Font: Montserrat Black atau Bebas Neue (cek lisensi; keduanya OFL).
- Putih, outline hitam 4–6 px, sedikit drop shadow.
- Posisi: sepertiga atas layar. Hindari 20% bawah dan strip kanan (UI Shorts).
- Animasi masuk: scale 0.8 → 1.05 → 1.0 dalam 6 frame + fade in; keluar: fade 4 frame.
- Bisa dibuat di Blender (Text object di depan kamera / VSE) atau ditambahkan saat assembly dengan ffmpeg `drawtext`.

---

## 6. Aturan loop (paling penting)
1. **Frame terakhir video harus identik secara visual dengan frame pertama.** Implementasi: shot 9 berakhir dengan kamera, objek, dan material di state yang sama persis dengan frame 1 shot 1 (gunakan scene/collection yang sama, bukan duplikat yang di-tweak).
2. Noise plasma harus sinkron: gunakan offset waktu noise yang membuat state akhir = state awal (mis. noise di-drive oleh `frame % N` atau 4D noise dengan W yang berputar sinus/cos).
3. Crossfade 4–6 frame dari akhir shot 9 ke frame awal shot 1 **di dalam video** (frame terakhir video blend menuju frame pertama).
4. Audio: VO berhenti tepat setelah "Cahaya ini…"; musik dipotong pada beat yang sama dengan detik 0; tail musik di-crossfade ke awal.
5. **Verifikasi otomatis**: ekstrak frame pertama dan terakhir, hitung SSIM (`ffmpeg -lavfi ssim`). Target SSIM ≥ 0.95.

---

## 7. Struktur proyek yang disarankan
```
project/
  audio/            vo_raw.mp3, vo_clean.wav, music.wav, sfx/
  scripts/
    00_clean_vo.py        # silencedetect, potong jeda, loudnorm → vo_clean.wav, timing.json
    01_build_scene.py     # membangun semua objek, material, kamera per shot
    02_render.py          # render tiap shot ke renders/shotXX/
    03_assemble.py        # ffmpeg: gabung shot, teks, audio, crossfade loop
    04_check_loop.py      # SSIM frame awal vs akhir
  renders/
  timing.json
  final/short_cahaya.mp4
```
Jalankan Blender headless: `blender -b -P scripts/01_build_scene.py`.

---

## 8. Checklist QA sebelum upload
- [ ] Frame pertama langsung dramatis, tanpa logo/intro
- [ ] Perubahan visual tiap ≤ 2 dtk
- [ ] Foton konsisten (ukuran/warna/glow) di semua shot
- [ ] Teks tidak tertutup UI Shorts
- [ ] SSIM frame awal vs akhir ≥ 0.95
- [ ] VO jelas di atas musik (musik ±-18 dB di bawah VO)
- [ ] Tonton 3× berturut-turut: sambungan loop tidak terasa
- [ ] Durasi final ≤ 30 dtk (idealnya)

## 9. Catatan fakta (untuk caption/komentar)
- Waktu foton keluar dari inti Matahari: estimasi ~10.000–170.000 tahun tergantung model; "100.000 tahun" dipakai sebagai angka bulat.
- Suhu inti Matahari: ~15 juta °C.
- Cahaya dari permukaan Matahari ke Bumi: ~8 menit 20 detik.
