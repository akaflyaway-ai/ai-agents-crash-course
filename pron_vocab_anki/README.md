# American English Pronunciation (Anki Deck)

A **separate** 218-card deck focused on **pronunciation**, not vocabulary
meaning. 200 cards are **minimal pairs** — two words that differ by one tricky
sound — plus an 18-card **Vowels & Diphthongs** section. Targeted contrasts:

R/L · F/P · B/V · V/W · TH (θ and ð) · long/short E (iː/ɪ) · A/E (æ/ɛ) ·
Ah/Uh (ɑ/ʌ) · Z/S · S/SH · CH/SH · J/Y · N/NG · final-consonant voicing ·
key vowels & diphthongs (eɪ, aɪ, ɔɪ, aʊ, oʊ, ɝ, ə, …).

Every card shows an **articulation diagram** (inline SVG, no internet needed):
- **consonants** → a side-view **mouth profile** with tongue position + lip
  shape and a voiced/quiet badge;
- **vowels** → the **IPA vowel chart** (tongue height × backness) with the vowel
  plotted, and an **arrow** for diphthongs (start → end).

**Front:** the pair (e.g. **right ↔ light**) + the sound label; both words'
human audio play so you hear the difference — then say both.
**Back:** the articulation diagram, each word's **IPA** + **easy respelling**, a
**mouth/tongue tip**, and a **practice phrase**.

## Files
- `american_pronunciation.apkg` — the built deck (no audio yet). Import to try it.
- `cards.json` — editable source of all 218 cards.
- `diagrams.py` — builds the SVG articulation diagrams from each Sound label.
- `generate_deck.py` — rebuilds the `.apkg` from `cards.json` (+ diagrams).
- `add_pron_audio.py` — fetches human audio for BOTH words of each card.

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
