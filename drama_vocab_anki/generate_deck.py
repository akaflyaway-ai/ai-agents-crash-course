#!/usr/bin/env python3
"""Build the "American Drama: Everyday English" Anki deck (.apkg) from cards.json.

A separate deck of ~200 conversational words/expressions heard in contemporary
American TV dramas (e.g. Shrinking): therapy talk, phrasal verbs, modern slang,
relationship/emotion vocabulary and idioms. It reuses the exact card layout and
styling of the user's existing LA deck, but with its own model + deck ids so it
imports as a completely separate deck.

Card fields: Word, IPA, EasyPronunciation, PartOfSpeech, Definition, Example,
MemoryTip, ImageURL. The ImageURL is built from each card's short image_prompt
via pollinations.ai (rendered on demand in Anki). Add human-voice audio
afterwards with ../la_vocab_anki/add_forvo_audio.py.

Usage:
    pip install genanki
    python generate_deck.py
"""
import json
import os
import re
import urllib.parse

import genanki

HERE = os.path.dirname(os.path.abspath(__file__))
CARDS_PATH = os.path.join(HERE, "cards.json")
OUT_PATH = os.path.join(HERE, "drama_conversational_vocab.apkg")

# Own ids (distinct from the LA deck) so this is a fully separate deck/note type.
MODEL_ID = 1716094501
DECK_ID = 1716094502
DECK_NAME = "American Drama: Everyday English"

IMG_W, IMG_H = 640, 384


def image_url(prompt: str) -> str:
    enc = urllib.parse.quote(prompt, safe="")
    return (f"https://image.pollinations.ai/prompt/{enc}"
            f"?width={IMG_W}&height={IMG_H}&nologo=true")


# Identical layout/CSS to the user's "LA Vocab Model" (label "Example" not "In LA").
MODEL = genanki.Model(
    MODEL_ID,
    "Drama Vocab Model",
    fields=[
        {"name": "Word"}, {"name": "IPA"}, {"name": "EasyPronunciation"},
        {"name": "PartOfSpeech"}, {"name": "Definition"}, {"name": "Example"},
        {"name": "MemoryTip"}, {"name": "ImageURL"},
    ],
    templates=[{
        "name": "Word -> Meaning",
        "qfmt": """
<div class="word">{{Word}}</div>
<div class="image"><img src="{{ImageURL}}" onerror="this.style.display='none'"></div>
""",
        "afmt": """
{{FrontSide}}
<hr>
<div class="back">
  <div class="row">
    <span class="label">Pron.</span>
    <span class="ipa">{{IPA}}</span>
    &nbsp;&nbsp;<span class="easy">"{{EasyPronunciation}}"</span>
  </div>
  <div class="row"><span class="pos">{{PartOfSpeech}}</span></div>
  <div class="row">
    <span class="label">Meaning</span>
    <span class="definition">{{Definition}}</span>
  </div>
  <div class="row">
    <span class="label">Example</span>
    <div class="example">{{Example}}</div>
  </div>
  <div class="row">
    <span class="label">Tip</span>
    <div class="tip">{{MemoryTip}}</div>
  </div>
</div>
""",
    }],
    css="""
.card { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    color: #1c1c1e; background: #fafafa; text-align: center; padding: 24px 16px; line-height: 1.45; }
.word { font-size: 56px; font-weight: 800; letter-spacing: -0.5px; margin: 8px 0 20px; color: #0a0a0a; }
.image { margin: 16px auto 8px; max-width: 90%; }
.image img { max-width: 100%; max-height: 360px; border-radius: 14px;
    box-shadow: 0 6px 18px rgba(0,0,0,0.15); object-fit: cover; }
hr { border: none; border-top: 1px solid #d8d8d8; margin: 22px auto; width: 70%; }
.back { text-align: left; max-width: 540px; margin: 0 auto; font-size: 18px; }
.row { margin: 10px 0; }
.label { display: inline-block; font-size: 12px; font-weight: 700; letter-spacing: 0.7px;
    text-transform: uppercase; color: #fff; background: #b04a2f; padding: 3px 9px;
    border-radius: 999px; margin-right: 8px; vertical-align: middle; }
.ipa { font-family: "Charis SIL", "Doulos SIL", "DejaVu Sans", "Lucida Sans Unicode", serif;
    font-size: 22px; color: #2a2a2a; }
.easy { font-size: 18px; color: #555; font-style: italic; }
.pos { display: inline-block; font-size: 13px; font-weight: 600; color: #b04a2f;
    background: #fdecd6; padding: 2px 10px; border-radius: 6px; margin-top: 4px; }
.definition { font-size: 18px; color: #1c1c1e; }
.example { font-size: 17px; background: #fff; border-left: 4px solid #e08a3c; padding: 10px 14px;
    border-radius: 6px; color: #2a2a2a; font-style: italic; }
.tip { font-size: 15px; color: #555; background: #f1f1f1; padding: 10px 14px; border-radius: 6px; }
.nightMode.card { background: #1c1c1e; color: #f2f2f2; }
.nightMode .word { color: #ffffff; }
.nightMode hr { border-top-color: #3a3a3a; }
.nightMode .example { background: #2a2a2a; color: #f0f0f0; border-left-color: #e08a3c; }
.nightMode .tip { background: #2a2a2a; color: #d0d0d0; }
.nightMode .ipa { color: #f0f0f0; }
.nightMode .easy { color: #b0b0b0; }
.nightMode .pos { background: #3a2a1a; color: #f0b070; }
.nightMode .definition { color: #f0f0f0; }
.nightMode .label { background: #c4633f; }
""",
)


def slug(word: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", word.lower()).strip("_")


def main() -> None:
    with open(CARDS_PATH, encoding="utf-8") as fh:
        cards = json.load(fh)

    deck = genanki.Deck(DECK_ID, DECK_NAME)
    for c in cards:
        note = genanki.Note(
            model=MODEL,
            fields=[
                c["word"], c["ipa"], c["easy"], c["pos"],
                c["definition"], c["example"], c["tip"],
                image_url(c["image_prompt"]),
            ],
            guid=genanki.guid_for("drama_" + slug(c["word"])),
        )
        deck.add_note(note)

    genanki.Package(deck).write_to_file(OUT_PATH)
    print(f"Wrote {OUT_PATH}")
    print(f"  cards: {len(cards)}")


if __name__ == "__main__":
    main()
