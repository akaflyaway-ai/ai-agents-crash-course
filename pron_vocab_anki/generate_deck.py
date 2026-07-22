#!/usr/bin/env python3
"""Build the "American English Pronunciation (Minimal Pairs)" Anki deck.

~200 minimal-pair cards focused on the trickiest American English sounds
(R/L, F/P, B/V, TH, vowel length, final-consonant voicing, ...). Each card shows
a confusable pair; the front plays BOTH words' human audio so you train your ear
on the contrast; the back shows each word's IPA + easy respelling, a mouth/tongue
tip, and a practice phrase.

Fields: Word, WordIPA, WordResp, Pair, PairIPA, PairResp, Sound, Tip, Phrase,
WordAudio, PairAudio. The two audio fields start empty; fill them with
add_pron_audio.py (human Forvo voices for both words), then re-import.

Usage:
    pip install genanki
    python generate_deck.py
"""
import json
import os
import re

import genanki

from diagrams import articulation_for

HERE = os.path.dirname(os.path.abspath(__file__))
CARDS_PATH = os.path.join(HERE, "cards.json")
OUT_PATH = os.path.join(HERE, "american_pronunciation.apkg")

MODEL_ID = 1841556201
DECK_ID = 1841556202
DECK_NAME = "American English Pronunciation (Minimal Pairs)"

MODEL = genanki.Model(
    MODEL_ID,
    "Pronunciation Pair Model",
    fields=[
        {"name": "Word"}, {"name": "WordIPA"}, {"name": "WordResp"},
        {"name": "Pair"}, {"name": "PairIPA"}, {"name": "PairResp"},
        {"name": "Sound"}, {"name": "Tip"}, {"name": "Phrase"},
        {"name": "Articulation"},
        {"name": "WordAudio"}, {"name": "PairAudio"},
    ],
    templates=[{
        "name": "Hear the contrast",
        "qfmt": """
<div class="sound">{{Sound}}</div>
<div class="pair">
  <span class="w">{{Word}}</span>
  <span class="vs">&harr;</span>
  <span class="w">{{Pair}}</span>
</div>
<div class="audio">{{WordAudio}} {{PairAudio}}</div>
<div class="hint">Say both. Which sound is which?</div>
""",
        "afmt": """
{{FrontSide}}
<hr>
<div class="back">
  <div class="artic">{{Articulation}}</div>
  <div class="entry">
    <span class="w">{{Word}}</span>
    <span class="ipa">{{WordIPA}}</span>
    <span class="resp">{{WordResp}}</span>
    <span class="a">{{WordAudio}}</span>
  </div>
  <div class="entry">
    <span class="w">{{Pair}}</span>
    <span class="ipa">{{PairIPA}}</span>
    <span class="resp">{{PairResp}}</span>
    <span class="a">{{PairAudio}}</span>
  </div>
  <div class="tip"><b>How to say it:</b> {{Tip}}</div>
  <div class="phrase">{{Phrase}}</div>
</div>
""",
    }],
    css="""
.card { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    color: #1c1c1e; background: #fafafa; text-align: center; padding: 24px 16px; line-height: 1.45; }
.sound { display: inline-block; font-size: 13px; font-weight: 700; letter-spacing: 0.5px;
    color: #fff; background: #2f6db0; padding: 4px 12px; border-radius: 999px; margin-bottom: 18px; }
.pair { font-size: 44px; font-weight: 800; color: #0a0a0a; margin: 6px 0; }
.pair .vs { color: #2f6db0; margin: 0 14px; font-weight: 600; }
.hint { font-size: 14px; color: #888; margin-top: 12px; font-style: italic; }
.audio { margin-top: 10px; }
hr { border: none; border-top: 1px solid #d8d8d8; margin: 22px auto; width: 70%; }
.back { text-align: left; max-width: 540px; margin: 0 auto; }
.entry { font-size: 22px; margin: 8px 0; }
.entry .w { font-weight: 700; margin-right: 10px; }
.entry .ipa { font-family: "Charis SIL", "Doulos SIL", "DejaVu Sans", serif; color: #2f6db0; margin-right: 8px; }
.entry .resp { font-size: 16px; color: #666; font-style: italic; }
.entry .a { margin-left: 6px; }
.tip { font-size: 15px; color: #333; background: #eef3f9; border-left: 4px solid #2f6db0;
    padding: 10px 14px; border-radius: 6px; margin-top: 16px; }
.phrase { font-size: 16px; color: #444; font-style: italic; margin-top: 10px; }
.artic { text-align: center; margin: 4px 0 14px; }
.artic-wrap svg { background: #fff; border: 1px solid #eee; border-radius: 10px; margin: 2px; }
.nightMode .artic-wrap svg { background: #f3f3f3; }
.nightMode.card { background: #1c1c1e; color: #f2f2f2; }
.nightMode .pair { color: #ffffff; }
.nightMode hr { border-top-color: #3a3a3a; }
.nightMode .entry .ipa { color: #7db1ff; }
.nightMode .entry .resp { color: #aaa; }
.nightMode .tip { background: #23303d; color: #e8e8e8; border-left-color: #2f6db0; }
.nightMode .phrase { color: #ccc; }
""",
)


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def main() -> None:
    with open(CARDS_PATH, encoding="utf-8") as fh:
        cards = json.load(fh)

    deck = genanki.Deck(DECK_ID, DECK_NAME)
    for c in cards:
        note = genanki.Note(
            model=MODEL,
            fields=[
                c["word"], c["word_ipa"], c["word_resp"],
                c["pair"], c["pair_ipa"], c["pair_resp"],
                c["sound"], c["tip"], c["phrase"],
                articulation_for(c["sound"]),
                "", "",  # WordAudio, PairAudio -> filled by add_pron_audio.py
            ],
            tags=[slug(c.get("section", "Minimal Pairs")), slug(c["sound"].split("—")[0])],
            guid=genanki.guid_for("pron_" + slug(c["word"] + "_" + c["pair"])),
        )
        deck.add_note(note)

    genanki.Package(deck).write_to_file(OUT_PATH)
    print(f"Wrote {OUT_PATH}")
    print(f"  cards: {len(cards)}")


if __name__ == "__main__":
    main()
