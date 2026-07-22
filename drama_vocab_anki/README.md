# American Drama: Everyday English — Anki Deck

A **separate** 200-card deck of everyday conversational English heard in
contemporary American TV dramas / comedy-dramas like **Shrinking** — therapy
talk, common phrasal verbs, modern slang, relationship & emotion vocabulary, and
idioms. It is independent from the LA vocab deck (its own note type + deck id)
but uses the **same card format and look**.

Each card: **Word** + AI image on the front; on the back **IPA** (General
American), **easy respelling**, **part of speech**, **definition**, a natural
**drama-style example**, a **memory tip**, and (after the audio step) a 🔊
**human-voice** play button.

## Files
- `drama_conversational_vocab.apkg` — the built deck. **Import this into Anki.**
- `cards.json` — editable source of all 200 cards.
- `generate_deck.py` — rebuilds the `.apkg` from `cards.json`.

## Import
Anki → **File ▸ Import** → `drama_conversational_vocab.apkg`. It appears as its
own deck, "American Drama: Everyday English" (separate from your LA deck).

## Rebuild
```bash
pip install genanki
python generate_deck.py
```
Images are generated on demand from each card's `image_prompt` via
pollinations.ai (needs internet when reviewing).

## Add real human voice (Forvo)
Reuse the same script and Forvo key as the LA deck:
```bash
pip install requests edge-tts
FORVO_KEY=your_key python ../la_vocab_anki/add_forvo_audio.py \
    drama_conversational_vocab.apkg drama_conversational_vocab_audio.apkg
```
It adds an `Audio` field + play button, fetches Forvo (US-accent preferred),
falls back to Wikimedia Commons, then neural-TTS for anything missing, and is
idempotent (re-runs never re-spend Forvo quota). Then import the
`..._audio.apkg`.

## Categories
Therapy & Emotions · Everyday Phrasal Verbs · Relationships, Dating & Family ·
Modern Slang & Casual Adjectives · Idioms & Common Expressions ·
Conversational Reactions · Everyday Situations.
