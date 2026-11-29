# Naskah (script) formula

Language: casual spoken Indonesian (kamu/aku, "nggak", "ngedip", "gila"), short sentences, no textbook words
unless named once as the "fancy term" (e.g. *orbicularis oculi*). 70–110 words ≈ 30–42 s.

## Structure
1. **Hook (0–3 s)** – a claim about the viewer or a myth-flip, said over the most dramatic visual.
   "Kalau kucing ngedip pelan ke kamu, itu bukan ngantuk, tapi pesan." · "Mata kamu kedutan? Itu bukan pertanda
   kalo lagi ada yang kangen" · "Kamu bakal nguap sebelum video ini selesai." · "Cahaya ini butuh 100.000 tahun
   buat sampai ke mata kamu."
2. **Escalate** – "Dan ... lebih dalam dari yang kamu kira." then the mechanism, one idea per sentence.
3. **Proof** – one concrete study/number (year, country, journal), said simply.
4. **Twist** – "Yang lebih gila, ..." / "Bahkan ada studi yang nemuin ...".
5. **Why it matters / payoff** – the emotional or practical point.
6. **Ending** – loop line that runs into the hook ("Jadi, mulai sekarang ingat satu hal," → hook), or a
   callback ("Aku udah kasih tahu dari awal…"), or (health topics) a safe "kalau begini, periksa ke dokter."

## Rules
- Each line in naskah.txt = one breath (speech run); 3–12 words. This is also roughly a shot.
- Write numbers as the VO says them in naskah for TTS ("dua ribu dua puluh" if TTS misreads digits), show
  digits in captions.
- Sensitive topics (bullying, self-harm): safe-messaging — hope/help ending, no method, no glorifying.
- Verify every fact; give the user a 2–3 line source note for the video description.

## TTS notes (ElevenLabs)
- Model eleven_multilingual_v2, voice from .env (user's preferred Indonesian male voice "Pratama"; ask if
  unsure). `with-timestamps` gives exact char times → words.json without whisper.
- Ellipses "…" and line breaks give natural pauses; 00_vo.py tightens pauses > 0.35 s.
- Regenerate a single line by editing naskah and rerunning; cost is per character.
