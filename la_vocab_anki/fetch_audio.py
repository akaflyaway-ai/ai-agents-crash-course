#!/usr/bin/env python3
"""Fetch real human (US-accent) pronunciations for the deck words into media/.

Run this on a machine with normal internet access (the cloud sandbox blocks the
audio hosts). After it finishes, run generate_deck.py again and the .apkg will
bundle the audio and auto-play it on each card.

Sources, in order of preference:
  1. Wikimedia Commons / Lingua Libre  -- real native speakers, CC-licensed,
     freely redistributable. No API key needed.
  2. Forvo (optional fallback)         -- real native speakers, much broader,
     needs a free API key in the FORVO_KEY env var. Free-tier audio is
     CC-BY-NC-SA: fine for personal use.

Usage:
    pip install requests
    python fetch_audio.py                 # Commons only
    FORVO_KEY=xxxxx python fetch_audio.py # Commons first, Forvo for gaps
"""
import json
import os
import re
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA_DIR = os.path.join(HERE, "media")
UA = "LA-Vocab-Anki/1.0 (personal study deck)"
FORVO_KEY = os.environ.get("FORVO_KEY", "").strip()


def slug(word: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", word.lower()).strip("_")


def already_have(stem: str) -> bool:
    return os.path.exists(os.path.join(MEDIA_DIR, f"{stem}.mp3"))


def save(stem: str, content: bytes) -> None:
    with open(os.path.join(MEDIA_DIR, f"{stem}.mp3"), "wb") as fh:
        fh.write(content)


def from_commons(word: str) -> bytes | None:
    """Find a US-accent Lingua Libre recording on Commons and download it."""
    api = "https://commons.wikimedia.org/w/api.php"
    # Lingua Libre English files look like: LL-Q1860 (eng)-<speaker>-<word>.wav
    search = f'intitle:"LL-Q1860 (eng)" intitle:"-{word}.wav"'
    r = requests.get(api, params={
        "action": "query", "format": "json", "list": "search",
        "srsearch": search, "srnamespace": 6, "srlimit": 10,
    }, headers={"User-Agent": UA}, timeout=20)
    r.raise_for_status()
    hits = r.json().get("query", {}).get("search", [])
    # Prefer titles tagged with a US speaker where possible; otherwise take any.
    titles = [h["title"] for h in hits]
    titles.sort(key=lambda t: (("-US" not in t and "United_States" not in t), t))
    for title in titles:
        info = requests.get(api, params={
            "action": "query", "format": "json", "prop": "imageinfo",
            "iiprop": "url", "titles": title,
        }, headers={"User-Agent": UA}, timeout=20).json()
        for page in info.get("query", {}).get("pages", {}).values():
            url = page.get("imageinfo", [{}])[0].get("url")
            if url:
                audio = requests.get(url, headers={"User-Agent": UA}, timeout=30)
                if audio.ok and audio.content:
                    return audio.content
    return None


def from_forvo(word: str) -> bytes | None:
    if not FORVO_KEY:
        return None
    url = (f"https://apifree.forvo.com/key/{FORVO_KEY}/format/json/"
           f"action/word-pronunciations/word/{requests.utils.quote(word)}/"
           f"language/en/country/United%20States/order/rate-desc/limit/1")
    r = requests.get(url, headers={"User-Agent": UA}, timeout=20)
    if not r.ok:
        return None
    items = r.json().get("items", [])
    if not items:
        return None
    mp3 = items[0].get("pathmp3")
    if not mp3:
        return None
    audio = requests.get(mp3, headers={"User-Agent": UA}, timeout=30)
    return audio.content if audio.ok else None


def main() -> None:
    os.makedirs(MEDIA_DIR, exist_ok=True)
    with open(os.path.join(HERE, "cards.json"), encoding="utf-8") as fh:
        cards = json.load(fh)

    got, missing = 0, []
    for c in cards:
        word, stem = c["word"], slug(c["word"])
        if already_have(stem):
            got += 1
            continue
        audio = None
        try:
            audio = from_commons(word) or from_forvo(word)
        except Exception as exc:  # noqa: BLE001 - keep going on any one word
            print(f"  ! {word}: {exc}", file=sys.stderr)
        if audio:
            save(stem, audio)
            got += 1
            print(f"  + {word}")
        else:
            missing.append(word)
            print(f"  - {word} (no human recording found)")
        time.sleep(0.3)  # be polite to the APIs

    print(f"\nDone. {got}/{len(cards)} words have audio.")
    if missing:
        print(f"No recording for {len(missing)}: {', '.join(missing)}")
        if not FORVO_KEY:
            print("Tip: set FORVO_KEY to fill more gaps with Forvo recordings.")
    print("Now run: python generate_deck.py")


if __name__ == "__main__":
    main()
