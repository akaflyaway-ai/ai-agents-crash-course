# American English Pronunciation — Minimal Pairs (Anki Deck)

A **separate** 200-card deck focused on **pronunciation**, not vocabulary
meaning. Every card is a **minimal pair** — two words that differ by one tricky
sound — targeting the contrasts that are hardest for many learners:

R/L · F/P · B/V · V/W · TH (θ and ð) · long/short E (iː/ɪ) · A/E (æ/ɛ) ·
Ah/Uh (ɑ/ʌ) · Z/S · S/SH · CH/SH · J/Y · N/NG · final-consonant voicing ·
other key vowels (oʊ/ɔ, ʊ/uː).

**Front:** the pair (e.g. **right ↔ light**) + the sound label; both words'
human audio play so you hear the difference — then say both.
**Back:** each word's **IPA** + **easy respelling**, a **mouth/tongue tip**, and
a **practice phrase**.

## Files
- `american_pronunciation.apkg` — the built deck (no audio yet). Import to try it.
- `cards.json` — editable source of all 200 pairs.
- `generate_deck.py` — rebuilds the `.apkg` from `cards.json`.
- `add_pron_audio.py` — fetches human audio for BOTH words of each pair.

## Import
Anki → **File ▸ Import** → `american_pronunciation.apkg`. It appears as its own
deck, separate from the LA and Drama decks.

## Add human voice for both words (Forvo)
This is the point of a pronunciation deck, so do this step:
```bash
pip install requests edge-tts
FORVO_KEY=your_key python add_pron_audio.py \
    american_pronunciation.apkg american_pronunciation_audio.apkg
```
Then import `american_pronunciation_audio.apkg`. For each card it fills
**WordAudio** and **PairAudio** (US Forvo voice preferred → Wikimedia Commons →
neural TTS), so the card plays both words. Repeated words are fetched once, and
re-runs skip words that already have audio (no wasted Forvo quota).

Diagnose one word: `FORVO_KEY=... python add_pron_audio.py --test thin`
Knobs: `NO_TTS=1`, `NO_COMMONS=1`, `TTS_VOICE=en-US-GuyNeural`,
`FORVO_HOST=apicommercial.forvo.com`.

## Rebuild
```bash
pip install genanki
python generate_deck.py
```
Edit `cards.json` and re-run. Fixed model/deck ids → re-imports update instead
of duplicating.
