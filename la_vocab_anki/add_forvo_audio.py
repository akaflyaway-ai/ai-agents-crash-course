#!/usr/bin/env python3
"""Add real human-voice pronunciations (Forvo) to an existing Anki .apkg.

It edits your deck in place-safely: it preserves every card, image, subdeck and
field, ADDS an "Audio" field to the note type, shows a play button on the answer
side next to the pronunciation, downloads one human recording per word from
Forvo (US accent preferred), bundles the mp3s, and writes a new .apkg.

This is needed because the build sandbox has no internet; run it on your own
machine, where your Forvo key and network work.

Usage:
    pip install requests
    FORVO_KEY=your_key python add_forvo_audio.py la_vocab_deck.apkg la_vocab_deck_audio.apkg

Options via env:
    FORVO_KEY    your Forvo API key (required for Forvo)
    FORVO_HOST   force a host, e.g. apicommercial.forvo.com (paid) or apifree.forvo.com
    NO_COMMONS=1 skip the free Wikimedia Commons fallback
"""
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import time
import zipfile

import requests

UA = "LA-Vocab-Anki/1.0 (personal study deck)"
FORVO_KEY = os.environ.get("FORVO_KEY", "").strip()
FORVO_HOST_ENV = os.environ.get("FORVO_HOST", "").strip()
USE_COMMONS = os.environ.get("NO_COMMONS", "") != "1"
USE_TTS = os.environ.get("NO_TTS", "") != "1"          # neural-TTS fallback
TTS_VOICE = os.environ.get("TTS_VOICE", "en-US-AriaNeural")
FORVO_HOSTS = [FORVO_HOST_ENV] if FORVO_HOST_ENV else [
    "apicommercial.forvo.com",  # paid keys
    "apifree.forvo.com",        # free keys
]
_working_host = None


def slug(word: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", word.lower()).strip("_")


# ---------------------------------------------------------------- audio sources
def _forvo_url(host: str, word: str) -> str:
    return (f"https://{host}/key/{FORVO_KEY}/format/json/"
            f"action/word-pronunciations/word/{requests.utils.quote(word)}/language/en")


def _detect_host(probe: str = "city") -> str | None:
    global _working_host
    if _working_host:
        return _working_host
    if not FORVO_KEY:
        return None
    for host in FORVO_HOSTS:
        try:
            r = requests.get(_forvo_url(host, probe), headers={"User-Agent": UA}, timeout=20)
        except Exception as exc:  # noqa: BLE001
            print(f"  forvo host {host}: {exc}", file=sys.stderr)
            continue
        if r.ok and r.headers.get("content-type", "").startswith("application/json"):
            print(f"Using Forvo host: {host}")
            _working_host = host
            return host
        print(f"  forvo host {host}: HTTP {r.status_code} {r.text[:160]}", file=sys.stderr)
    return None


def from_forvo(word: str) -> bytes | None:
    host = _detect_host()
    if not host:
        return None
    try:
        r = requests.get(_forvo_url(host, word), headers={"User-Agent": UA}, timeout=20)
        if not r.ok:
            return None
        items = r.json().get("items", [])
    except Exception:  # noqa: BLE001
        return None
    if not items:
        return None
    items.sort(key=lambda it: (
        it.get("country") != "United States",      # prefer US accent
        -int(it.get("rate", 0) or 0),              # then highest rated
        -int(it.get("num_votes", 0) or 0),
    ))
    mp3 = items[0].get("pathmp3")
    if not mp3:
        return None
    a = requests.get(mp3, headers={"User-Agent": UA}, timeout=30)
    return a.content if a.ok and a.content else None


def from_commons(word: str) -> bytes | None:
    if not USE_COMMONS:
        return None
    api = "https://commons.wikimedia.org/w/api.php"
    try:
        r = requests.get(api, params={
            "action": "query", "format": "json", "list": "search",
            "srsearch": f'intitle:"LL-Q1860 (eng)" intitle:"-{word}.wav"',
            "srnamespace": 6, "srlimit": 8,
        }, headers={"User-Agent": UA}, timeout=20)
        r.raise_for_status()
        titles = [h["title"] for h in r.json().get("query", {}).get("search", [])]
    except Exception:  # noqa: BLE001
        return None
    titles.sort(key=lambda t: (("-US" not in t and "United_States" not in t), t))
    for title in titles:
        try:
            info = requests.get(api, params={
                "action": "query", "format": "json", "prop": "imageinfo",
                "iiprop": "url", "titles": title,
            }, headers={"User-Agent": UA}, timeout=20).json()
            for page in info.get("query", {}).get("pages", {}).values():
                url = page.get("imageinfo", [{}])[0].get("url")
                if url:
                    a = requests.get(url, headers={"User-Agent": UA}, timeout=30)
                    if a.ok and a.content:
                        return a.content
        except Exception:  # noqa: BLE001
            continue
    return None


def from_tts(word: str) -> bytes | None:
    """Neural-TTS fallback (synthetic). Tries edge-tts, then gTTS.

    Used only for words/phrases that have no human recording, so the deck
    reaches full coverage. Voices everywhere else stay human.
    """
    if not USE_TTS:
        return None
    # 1) edge-tts: Microsoft neural voices, very natural, free
    try:
        import asyncio
        import edge_tts
        tmp = tempfile.mktemp(suffix=".mp3")

        async def _go():
            await edge_tts.Communicate(word, TTS_VOICE).save(tmp)

        asyncio.run(_go())
        data = open(tmp, "rb").read()
        os.remove(tmp)
        if data:
            return data
    except Exception:  # noqa: BLE001 - fall through to gTTS
        pass
    # 2) gTTS: Google TTS, decent, free
    try:
        from gtts import gTTS
        tmp = tempfile.mktemp(suffix=".mp3")
        gTTS(word, lang="en", tld="com").save(tmp)  # tld=com -> US accent
        data = open(tmp, "rb").read()
        os.remove(tmp)
        return data or None
    except Exception:  # noqa: BLE001
        return None


# hook so the routine can be unit-tested offline
def get_audio(word: str) -> tuple[bytes | None, str]:
    a = from_forvo(word)
    if a:
        return a, "forvo"
    a = from_commons(word)
    if a:
        return a, "commons"
    a = from_tts(word)
    return (a, "tts") if a else (None, "")


# ----------------------------------------------------------------- apkg editing
SEP = "\x1f"  # Anki field separator


def add_audio_to_model(models: dict) -> str:
    """Add an 'Audio' field + answer-side render. Returns the model id touched."""
    # this deck has exactly one note type; pick the one with a 'Word' field
    target = None
    for mid, m in models.items():
        names = [f["name"] for f in m["flds"]]
        if "Word" in names:
            target = (mid, m)
            break
    if target is None:
        target = next(iter(models.items()))
    mid, m = target
    names = [f["name"] for f in m["flds"]]
    if "Audio" not in names:
        m["flds"].append({
            "name": "Audio", "ord": len(m["flds"]), "sticky": False,
            "rtl": False, "font": "Arial", "size": 20, "media": [],
            "description": "", "plainText": False, "collapsed": False,
            "excludeFromSearch": False,
        })
        for t in m["tmpls"]:
            if "{{Audio}}" not in t["afmt"]:
                t["afmt"] = t["afmt"].replace(
                    "</span>\n  </div>",
                    "</span>\n    &nbsp;&nbsp;<span class=\"audio\">{{Audio}}</span>\n  </div>",
                    1,
                )
                if "{{Audio}}" not in t["afmt"]:  # fallback if layout differs
                    t["afmt"] += '\n<div class="audio">{{Audio}}</div>'
    return mid


def main() -> None:
    in_apkg = sys.argv[1] if len(sys.argv) > 1 else "la_vocab_deck.apkg"
    out_apkg = sys.argv[2] if len(sys.argv) > 2 else "la_vocab_deck_audio.apkg"
    if not FORVO_KEY:
        print("WARNING: FORVO_KEY not set — will try free Commons source only.\n")

    work = tempfile.mkdtemp(prefix="apkg_")
    try:
        with zipfile.ZipFile(in_apkg) as z:
            z.extractall(work)

        db = os.path.join(work, "collection.anki2")
        con = sqlite3.connect(db)
        models = json.loads(con.execute("select models from col").fetchone()[0])
        target_mid = add_audio_to_model(models)
        con.execute("update col set models=?", (json.dumps(models),))
        # index of the Audio field within the target model
        tgt_model = models[str(target_mid)] if str(target_mid) in models else models[target_mid]
        audio_ord = [f["name"] for f in tgt_model["flds"]].index("Audio")

        media = json.loads(open(os.path.join(work, "media"), encoding="utf-8").read())
        next_idx = (max((int(k) for k in media), default=-1)) + 1
        name_to_idx = {v: k for k, v in media.items()}

        rows = con.execute("select id, mid, flds from notes").fetchall()
        got = {"forvo": 0, "commons": 0, "tts": 0}
        kept = 0
        missing = []
        now = int(time.time())
        for nid, mid, flds in rows:
            parts = flds.split(SEP)
            word = parts[0]
            if str(mid) == str(target_mid):
                # pad up to (and including) the Audio slot if it's a fresh deck
                while len(parts) <= audio_ord:
                    parts.append("")
                # idempotent: keep existing audio so re-runs don't re-spend quota
                if "[sound:" in parts[audio_ord]:
                    kept += 1
                else:
                    a, src = get_audio(word)
                    if a:
                        fname = f"la_audio_{slug(word)}.mp3"
                        if fname in name_to_idx:           # reuse existing media slot
                            idx = name_to_idx[fname]
                        else:
                            idx = str(next_idx)
                            next_idx += 1
                            media[idx] = fname
                            name_to_idx[fname] = idx
                        with open(os.path.join(work, idx), "wb") as fh:
                            fh.write(a)
                        parts[audio_ord] = f"[sound:{fname}]"
                        got[src] += 1
                        print(f"  + {word} ({src})")
                    else:
                        missing.append(word)
                        print(f"  - {word} (no recording)")
                    time.sleep(0.2)  # polite only when we actually hit the network
            con.execute("update notes set flds=?, mod=?, usn=-1 where id=?",
                        (SEP.join(parts), now, nid))

        con.commit()
        con.close()
        with open(os.path.join(work, "media"), "w", encoding="utf-8") as fh:
            json.dump(media, fh)

        if os.path.exists(out_apkg):
            os.remove(out_apkg)
        with zipfile.ZipFile(out_apkg, "w", zipfile.ZIP_DEFLATED) as z:
            for name in os.listdir(work):
                z.write(os.path.join(work, name), name)

        total = got["forvo"] + got["commons"] + got["tts"] + kept
        print(f"\nWrote {out_apkg}")
        print(f"  audio present: {total}/{len(rows)}  "
              f"(forvo: {got['forvo']}, commons: {got['commons']}, "
              f"tts: {got['tts']}, kept: {kept})")
        if missing:
            print(f"  still missing {len(missing)}: {', '.join(missing)}")
        print("Import this .apkg into Anki (it updates your existing cards).")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
