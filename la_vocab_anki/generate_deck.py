#!/usr/bin/env python3
"""Build the "Los Angeles B2-C1 Vocabulary" Anki deck (.apkg) from cards.json.

Each card carries: pictogram, word, part of speech, easy respelling,
General-American IPA, definition, an LA-themed example, a collocation, a theme
tag and (optionally) a human-voice audio clip.

Audio is opt-in: if media/<slug>.mp3 exists it is bundled and auto-played on the
card; otherwise the card simply has no sound. Run fetch_audio.py first to add
human pronunciations (see README.md).

Usage:
    pip install -r requirements.txt
    python generate_deck.py
"""
import json
import os
import re

import genanki

HERE = os.path.dirname(os.path.abspath(__file__))
CARDS_PATH = os.path.join(HERE, "cards.json")
MEDIA_DIR = os.path.join(HERE, "media")
OUT_PATH = os.path.join(HERE, "los_angeles_b2_c1_vocab.apkg")

# Fixed IDs so re-importing updates the same deck instead of duplicating it.
MODEL_ID = 1607392319
DECK_ID = 2059400110

DECK_NAME = "Los Angeles B2-C1 Vocabulary"


def slug(word: str) -> str:
    """Stable filename/guid stem, e.g. 'status symbol' -> 'status_symbol'."""
    return re.sub(r"[^a-z0-9]+", "_", word.lower()).strip("_")


MODEL = genanki.Model(
    MODEL_ID,
    "LA Vocab (picto + IPA + sound)",
    fields=[
        {"name": "Word"},
        {"name": "POS"},
        {"name": "Pictogram"},
        {"name": "Respelling"},
        {"name": "IPA"},
        {"name": "Audio"},
        {"name": "Definition"},
        {"name": "Example"},
        {"name": "Collocation"},
        {"name": "Theme"},
    ],
    templates=[
        {
            "name": "Recognition",
            "qfmt": """
                <div class="picto">{{Pictogram}}</div>
                <div class="word">{{Word}}</div>
                <div class="pos">{{POS}}</div>
                <div class="resp">{{Respelling}}</div>
                <div class="ipa">{{IPA}}</div>
                <div class="audio">{{Audio}}</div>
            """,
            "afmt": """
                {{FrontSide}}
                <hr id="answer">
                <div class="def">{{Definition}}</div>
                <div class="ex">{{Example}}</div>
                <div class="coll">collocation: <b>{{Collocation}}</b></div>
                <div class="theme">{{Theme}}</div>
            """,
        }
    ],
    css="""
        .card { font-family: -apple-system, Segoe UI, Arial, sans-serif;
                text-align: center; background: #faf8f5; color: #222; padding: 16px; }
        .picto { font-size: 64px; line-height: 1.1; margin: 10px 0; }
        .word  { font-size: 30px; font-weight: 700; }
        .pos   { font-size: 14px; font-style: italic; color: #888; }
        .resp  { font-size: 18px; color: #2e7d32; margin-top: 6px; }
        .ipa   { font-size: 18px; color: #6a1b9a; }
        .audio { margin-top: 8px; }
        .def   { font-size: 19px; margin-top: 10px; }
        .ex    { font-size: 17px; color: #1565c0; font-style: italic; margin-top: 8px; }
        .coll  { font-size: 14px; color: #555; margin-top: 8px; }
        .theme { display: inline-block; margin-top: 10px; padding: 2px 10px;
                 font-size: 12px; border-radius: 12px; background: #eee; color: #666; }
        .nightMode .card  { background: #1e1e1e; color: #eee; }
        .nightMode .resp  { color: #7bd88f; }
        .nightMode .ipa   { color: #d0a3f0; }
        .nightMode .ex    { color: #7db1ff; }
        .nightMode .theme { background: #333; color: #ccc; }
    """,
)


def main() -> None:
    with open(CARDS_PATH, encoding="utf-8") as fh:
        cards = json.load(fh)

    deck = genanki.Deck(DECK_ID, DECK_NAME)
    media_files = []
    with_audio = 0

    for c in cards:
        stem = slug(c["word"])
        audio_field = ""
        mp3 = os.path.join(MEDIA_DIR, f"{stem}.mp3")
        if os.path.exists(mp3):
            audio_field = f"[sound:{stem}.mp3]"
            media_files.append(mp3)
            with_audio += 1

        tag = re.sub(r"[^A-Za-z0-9]+", "", c["theme"])
        note = genanki.Note(
            model=MODEL,
            fields=[
                c["word"], c["pos"], c["picto"], c["resp"], c["ipa"],
                audio_field, c["definition"], c["example"],
                c["collocation"], c["theme"],
            ],
            tags=[tag],
            guid=genanki.guid_for(stem),
        )
        deck.add_note(note)

    genanki.Package(deck, media_files=media_files).write_to_file(OUT_PATH)
    print(f"Wrote {OUT_PATH}")
    print(f"  cards: {len(cards)}")
    print(f"  with human audio: {with_audio}/{len(cards)}"
          + ("  (run fetch_audio.py to add pronunciations)" if with_audio == 0 else ""))


if __name__ == "__main__":
    main()
