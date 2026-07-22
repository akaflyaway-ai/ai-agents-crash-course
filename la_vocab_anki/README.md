# Los Angeles B2–C1 Vocabulary — Anki Deck

A 300-card Anki deck for **upper-intermediate to advanced (CEFR B2–C1) English
vocabulary**, where every example sentence is set in **Los Angeles** to make the
words vivid and memorable.

Each card shows:

| Field | Example (`relentless`) |
|-------|------------------------|
| Pictogram (emoji memory cue) | 🔁💪 |
| Word + part of speech | **relentless** *(adjective)* |
| Easy respelling (stress in CAPS) | ri-LENT-luhs |
| IPA (General American) | /rɪˈlent.ləs/ |
| Audio (human voice, optional) | 🔊 auto-plays |
| Definition (plain B1 wording) | never stopping; not giving up |
| LA example sentence | *Making it in Hollywood takes relentless determination.* |
| Collocation | relentless determination |
| Theme tag | Ambition & Success |

## Files

- `los_angeles_b2_c1_vocab.apkg` — the built deck. **Import this into Anki.**
- `cards.json` — the editable source of all 300 cards.
- `generate_deck.py` — rebuilds the `.apkg` from `cards.json`.
- `fetch_audio.py` — downloads real human (US-accent) pronunciations into `media/`.
- `requirements.txt` — Python dependencies.

## Import (just use the deck)

Open Anki → **File ▸ Import** → choose `los_angeles_b2_c1_vocab.apkg`.

## Rebuild it yourself

```bash
pip install -r requirements.txt
python generate_deck.py
```

Edit `cards.json` and re-run to change content. The model and deck IDs are
fixed, so re-importing **updates** the existing cards instead of creating
duplicates.

## Add the human voice (audio)

Audio is not bundled by default because the build environment blocks the audio
hosts. To add real human pronunciations, run this where you have normal internet:

```bash
pip install requests
python fetch_audio.py                  # Wikimedia Commons / Lingua Libre (free, CC-licensed)
FORVO_KEY=your_key python fetch_audio.py   # also fill gaps from Forvo (needs a free key)
python generate_deck.py                # rebuild; audio is now bundled and auto-plays
```

- **Commons / Lingua Libre** recordings are real native speakers and freely
  redistributable.
- **Forvo** (optional) covers more words; its free-tier audio is CC-BY-NC-SA —
  fine for personal study.

`fetch_audio.py` reports any words it couldn't find a human recording for.

## Themes (13)

Urban Life · Wealth & Lifestyle · Ambition & Success · People & Personality ·
Traffic & Movement · Weather & Nature · Society · Entertainment & Media ·
Food & Culture · Emotions · Description · Verbs · Concepts
