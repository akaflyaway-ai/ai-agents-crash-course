"""Build la_vocab_deck.apkg containing three sub-decks of LA-life vocabulary."""
import urllib.parse
from pathlib import Path

import genanki

from generate_images import generate_all, safe_filename
from words import WORDS
from words_advanced import WORDS_ADVANCED
from words_mastery import WORDS_MASTERY

MODEL_ID = 1607392319
INTERMEDIATE_DECK_ID = 2059400110
ADVANCED_DECK_ID = 2059400111
MASTERY_DECK_ID = 2059400112
INTERMEDIATE_NAME = "LA Life::Intermediate (B1–B2)"
ADVANCED_NAME = "LA Life::Advanced (B2–C1)"
MASTERY_NAME = "LA Life::Mastery (C1)"
OUTPUT_FILE = Path(__file__).parent.parent / "la_vocab_deck.apkg"


def image_url_for(query: str) -> str:
    """Pollinations.ai generates a photorealistic image for the query on demand."""
    prompt = urllib.parse.quote(query, safe="")
    return (
        f"https://image.pollinations.ai/prompt/{prompt}"
        f"?width=640&height=480&nologo=true&model=flux"
    )


CSS = """
.card {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    color: #1c1c1e;
    background: #fafafa;
    text-align: center;
    padding: 24px 16px;
    line-height: 1.45;
}
.word {
    font-size: 56px;
    font-weight: 800;
    letter-spacing: -0.5px;
    margin: 8px 0 20px;
    color: #0a0a0a;
}
.image {
    margin: 16px auto 8px;
    max-width: 90%;
}
.image img {
    max-width: 100%;
    max-height: 360px;
    border-radius: 14px;
    box-shadow: 0 6px 18px rgba(0,0,0,0.15);
    object-fit: cover;
}
hr {
    border: none;
    border-top: 1px solid #d8d8d8;
    margin: 22px auto;
    width: 70%;
}
.back {
    text-align: left;
    max-width: 540px;
    margin: 0 auto;
    font-size: 18px;
}
.row { margin: 10px 0; }
.label {
    display: inline-block;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.7px;
    text-transform: uppercase;
    color: #fff;
    background: #b04a2f;
    padding: 3px 9px;
    border-radius: 999px;
    margin-right: 8px;
    vertical-align: middle;
}
.ipa {
    font-family: "Charis SIL", "Doulos SIL", "DejaVu Sans", "Lucida Sans Unicode", serif;
    font-size: 22px;
    color: #2a2a2a;
}
.easy {
    font-size: 18px;
    color: #555;
    font-style: italic;
}
.pos {
    display: inline-block;
    font-size: 13px;
    font-weight: 600;
    color: #b04a2f;
    background: #fdecd6;
    padding: 2px 10px;
    border-radius: 6px;
    margin-top: 4px;
}
.definition {
    font-size: 18px;
    color: #1c1c1e;
}
.example {
    font-size: 17px;
    background: #fff;
    border-left: 4px solid #e08a3c;
    padding: 10px 14px;
    border-radius: 6px;
    color: #2a2a2a;
    font-style: italic;
}
.tip {
    font-size: 15px;
    color: #555;
    background: #f1f1f1;
    padding: 10px 14px;
    border-radius: 6px;
}

/* Dark-mode adjustments for Anki's night mode */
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
"""

QFMT = """
<div class="word">{{Word}}</div>
<div class="image"><img src="{{ImageURL}}" onerror="this.style.display='none'"></div>
"""

AFMT = """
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
    <span class="label">In LA</span>
    <div class="example">{{Example}}</div>
  </div>
  <div class="row">
    <span class="label">Tip</span>
    <div class="tip">{{MemoryTip}}</div>
  </div>
</div>
"""

MODEL = genanki.Model(
    MODEL_ID,
    "LA Vocab Model",
    fields=[
        {"name": "Word"},
        {"name": "IPA"},
        {"name": "EasyPronunciation"},
        {"name": "PartOfSpeech"},
        {"name": "Definition"},
        {"name": "Example"},
        {"name": "MemoryTip"},
        {"name": "ImageURL"},
    ],
    templates=[
        {
            "name": "Word → Meaning",
            "qfmt": QFMT,
            "afmt": AFMT,
        }
    ],
    css=CSS,
)


def build_deck(deck_id: int, name: str, entries: list, guid_namespace: str,
               image_resolver=None) -> genanki.Deck:
    """Build a sub-deck.

    image_resolver(entry) -> str returns the value placed in the ImageURL
    field. Defaults to a remote Pollinations URL; pass a local-filename
    resolver for decks whose images are embedded as media.
    """
    if image_resolver is None:
        image_resolver = lambda e: image_url_for(e["image_query"])
    deck = genanki.Deck(deck_id, name)
    for entry in entries:
        note = genanki.Note(
            model=MODEL,
            fields=[
                entry["word"],
                entry["ipa"],
                entry["easy"],
                entry["pos"],
                entry["definition"],
                entry["example"],
                entry["tip"],
                image_resolver(entry),
            ],
            guid=genanki.guid_for(entry["word"], guid_namespace),
        )
        deck.add_note(note)
    return deck


def build() -> Path:
    intermediate = build_deck(
        INTERMEDIATE_DECK_ID, INTERMEDIATE_NAME, WORDS, "la-life-intermediate"
    )
    advanced = build_deck(
        ADVANCED_DECK_ID, ADVANCED_NAME, WORDS_ADVANCED, "la-life-advanced"
    )

    # Mastery (C1): generate stylized images locally and embed them as
    # media so the deck works fully offline. The ImageURL field stores
    # just the filename — Anki resolves it from the deck's media folder.
    image_paths = generate_all(WORDS_MASTERY)
    mastery = build_deck(
        MASTERY_DECK_ID,
        MASTERY_NAME,
        WORDS_MASTERY,
        "la-life-mastery",
        image_resolver=lambda e: safe_filename(e["word"]),
    )

    pkg = genanki.Package([intermediate, advanced, mastery])
    pkg.media_files = [str(p) for p in image_paths.values()]
    pkg.write_to_file(str(OUTPUT_FILE))
    return OUTPUT_FILE


if __name__ == "__main__":
    path = build()
    total = len(WORDS) + len(WORDS_ADVANCED) + len(WORDS_MASTERY)
    print(
        f"Wrote {path} ({path.stat().st_size:,} bytes, "
        f"{total} cards across 3 sub-decks)"
    )
