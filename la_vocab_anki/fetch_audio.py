#!/usr/bin/env python3
"""Fetch real human pronunciations for the deck words into media/.

Forvo is the PRIMARY source (you have a paid key); Wikimedia Commons / Lingua
Libre is a free fallback for any gaps. Run this on a machine with normal
internet, then run generate_deck.py again to bundle the audio.

Key fixes vs. the first version:
  * Paid/commercial Forvo keys must use the host apicommercial.forvo.com, NOT
    apifree.forvo.com. This script auto-detects the working host (or set
    FORVO_HOST explicitly).
  * It no longer hard-requires a US recording. It fetches ALL English
    pronunciations, prefers a US voice, and otherwise takes the highest-rated
    English one (so coverage is much higher).
  * It prints the real HTTP status / Forvo error so failures are visible.

Usage:
    pip install requests
    FORVO_KEY=your_key python fetch_audio.py
    FORVO_KEY=your_key python fetch_audio.py --test relentless   # diagnose one word
    FORVO_HOST=apicommercial.forvo.com FORVO_KEY=... python fetch_audio.py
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
FORVO_HOST_ENV = os.environ.get("FORVO_HOST", "").strip()
# Commercial host first (paid keys), then the free host.
FORVO_HOSTS = [FORVO_HOST_ENV] if FORVO_HOST_ENV else [
    "apicommercial.forvo.com",
    "apifree.forvo.com",
]
_working_host = None  # cached once detected


def slug(word: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", word.lower()).strip("_")


def already_have(stem: str) -> bool:
    return os.path.exists(os.path.join(MEDIA_DIR, f"{stem}.mp3"))


def save(stem: str, content: bytes) -> None:
    with open(os.path.join(MEDIA_DIR, f"{stem}.mp3"), "wb") as fh:
        fh.write(content)


def forvo_url(host: str, word: str) -> str:
    # All English pronunciations for the word (we pick the best one ourselves).
    return (f"https://{host}/key/{FORVO_KEY}/format/json/"
            f"action/word-pronunciations/word/{requests.utils.quote(word)}/"
            f"language/en")


def detect_host(word: str = "city") -> str | None:
    """Find which Forvo host actually answers for this key."""
    global _working_host
    if _working_host:
        return _working_host
    if not FORVO_KEY:
        return None
    for host in FORVO_HOSTS:
        try:
            r = requests.get(forvo_url(host, word), headers={"User-Agent": UA}, timeout=20)
        except Exception as exc:  # noqa: BLE001
            print(f"  host {host}: {exc}", file=sys.stderr)
            continue
        if r.ok and isinstance(r.json() if r.headers.get("content-type", "").startswith("application/json") else None, dict):
            print(f"Using Forvo host: {host}")
            _working_host = host
            return host
        print(f"  host {host}: HTTP {r.status_code} {r.text[:200]}", file=sys.stderr)
    return None


def from_forvo(word: str, verbose: bool = False) -> bytes | None:
    host = detect_host()
    if not host:
        return None
    r = requests.get(forvo_url(host, word), headers={"User-Agent": UA}, timeout=20)
    if verbose:
        print(f"  GET {forvo_url(host, word)}")
        print(f"  HTTP {r.status_code}: {r.text[:400]}")
    if not r.ok:
        return None
    items = r.json().get("items", [])
    if not items:
        return None
    # Prefer a US voice; then sort by rating and number of votes.
    items.sort(key=lambda it: (
        it.get("country") != "United States",
        -int(it.get("rate", 0) or 0),
        -int(it.get("num_votes", 0) or 0),
    ))
    mp3 = items[0].get("pathmp3")
    if not mp3:
        return None
    audio = requests.get(mp3, headers={"User-Agent": UA}, timeout=30)
    return audio.content if audio.ok else None


def from_commons(word: str) -> bytes | None:
    """Free fallback: a Lingua Libre recording on Wikimedia Commons."""
    api = "https://commons.wikimedia.org/w/api.php"
    search = f'intitle:"LL-Q1860 (eng)" intitle:"-{word}.wav"'
    try:
        r = requests.get(api, params={
            "action": "query", "format": "json", "list": "search",
            "srsearch": search, "srnamespace": 6, "srlimit": 10,
        }, headers={"User-Agent": UA}, timeout=20)
        r.raise_for_status()
    except Exception:  # noqa: BLE001
        return None
    titles = [h["title"] for h in r.json().get("query", {}).get("search", [])]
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


def main() -> None:
    os.makedirs(MEDIA_DIR, exist_ok=True)

    # Diagnostic mode: python fetch_audio.py --test <word>
    if len(sys.argv) >= 3 and sys.argv[1] == "--test":
        word = sys.argv[2]
        print(f"Testing Forvo for '{word}' ...")
        audio = from_forvo(word, verbose=True)
        print("Forvo returned audio." if audio else "Forvo returned NO audio.")
        return

    if not FORVO_KEY:
        print("WARNING: FORVO_KEY is not set; using free Commons source only.\n")

    with open(os.path.join(HERE, "cards.json"), encoding="utf-8") as fh:
        cards = json.load(fh)

    got, from_f, from_c, missing = 0, 0, 0, []
    for c in cards:
        word, stem = c["word"], slug(c["word"])
        if already_have(stem):
            got += 1
            continue
        audio, src = None, ""
        try:
            audio = from_forvo(word)
            if audio:
                src = "forvo"
            else:
                audio = from_commons(word)
                src = "commons" if audio else ""
        except Exception as exc:  # noqa: BLE001
            print(f"  ! {word}: {exc}", file=sys.stderr)
        if audio:
            save(stem, audio)
            got += 1
            from_f += src == "forvo"
            from_c += src == "commons"
            print(f"  + {word}  ({src})")
        else:
            missing.append(word)
            print(f"  - {word}  (no recording)")
        time.sleep(0.25)  # be polite / respect rate limits

    print(f"\nDone. {got}/{len(cards)} words have audio "
          f"(forvo: {from_f}, commons: {from_c}, already had: {got - from_f - from_c}).")
    if missing:
        print(f"\nStill missing {len(missing)} (mostly multi-word phrases Forvo lacks):")
        print("  " + ", ".join(missing))
    print("\nNow run: python generate_deck.py")


if __name__ == "__main__":
    main()
