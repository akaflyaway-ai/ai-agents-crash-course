#!/usr/bin/env python3
"""Add human audio for BOTH words of each minimal pair (Forvo) to the pronunciation deck.

Fills the WordAudio and PairAudio fields of american_pronunciation.apkg so each
card plays both words and you hear the contrast. Sources, in order: Forvo
(US-accent preferred) -> Wikimedia Commons -> neural TTS. Idempotent: words that
already have audio are skipped, so re-runs never re-spend Forvo quota.

Run locally (the build sandbox has no internet):
    pip install requests edge-tts
    FORVO_KEY=your_key python add_pron_audio.py american_pronunciation.apkg american_pronunciation_audio.apkg
    FORVO_KEY=your_key python add_pron_audio.py --test thin      # diagnose one word

Env: FORVO_KEY (required for Forvo), FORVO_HOST (force host), NO_COMMONS=1,
NO_TTS=1, TTS_VOICE (default en-US-AriaNeural).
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
SEP = "\x1f"
FORVO_KEY = os.environ.get("FORVO_KEY", "").strip()
FORVO_HOST_ENV = os.environ.get("FORVO_HOST", "").strip()
USE_COMMONS = os.environ.get("NO_COMMONS", "") != "1"
USE_TTS = os.environ.get("NO_TTS", "") != "1"
TTS_VOICE = os.environ.get("TTS_VOICE", "en-US-AriaNeural")
FORVO_HOSTS = [FORVO_HOST_ENV] if FORVO_HOST_ENV else [
    "apicommercial.forvo.com", "apifree.forvo.com",
]
_host = None


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def _forvo_url(host: str, word: str) -> str:
    return (f"https://{host}/key/{FORVO_KEY}/format/json/"
            f"action/word-pronunciations/word/{requests.utils.quote(word)}/language/en")


def _detect_host(probe="city"):
    global _host
    if _host:
        return _host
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
            _host = host
            return host
        print(f"  forvo host {host}: HTTP {r.status_code} {r.text[:150]}", file=sys.stderr)
    return None


def from_forvo(word, verbose=False):
    host = _detect_host()
    if not host:
        return None
    try:
        r = requests.get(_forvo_url(host, word), headers={"User-Agent": UA}, timeout=20)
        if verbose:
            print(f"  HTTP {r.status_code}: {r.text[:300]}")
        if not r.ok:
            return None
        items = r.json().get("items", [])
    except Exception:  # noqa: BLE001
        return None
    if not items:
        return None
    items.sort(key=lambda it: (
        it.get("country") != "United States",
        -int(it.get("rate", 0) or 0),
        -int(it.get("num_votes", 0) or 0),
    ))
    mp3 = items[0].get("pathmp3")
    if not mp3:
        return None
    a = requests.get(mp3, headers={"User-Agent": UA}, timeout=30)
    return a.content if a.ok and a.content else None


def from_commons(word):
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


def from_tts(word):
    if not USE_TTS:
        return None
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
    except Exception:  # noqa: BLE001
        pass
    try:
        from gtts import gTTS
        tmp = tempfile.mktemp(suffix=".mp3")
        gTTS(word, lang="en", tld="com").save(tmp)
        data = open(tmp, "rb").read()
        os.remove(tmp)
        return data or None
    except Exception:  # noqa: BLE001
        return None


def get_audio(word):
    a = from_forvo(word)
    if a:
        return a, "forvo"
    a = from_commons(word)
    if a:
        return a, "commons"
    a = from_tts(word)
    return (a, "tts") if a else (None, "")


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--test":
        w = sys.argv[2]
        print(f"Testing Forvo for '{w}' ...")
        print("got audio" if from_forvo(w, verbose=True) else "NO audio")
        return

    in_apkg = sys.argv[1] if len(sys.argv) > 1 else "american_pronunciation.apkg"
    out_apkg = sys.argv[2] if len(sys.argv) > 2 else "american_pronunciation_audio.apkg"
    if not FORVO_KEY:
        print("WARNING: FORVO_KEY not set — using free Commons/TTS only.\n")

    work = tempfile.mkdtemp(prefix="apkg_")
    cache = {}       # word -> filename (so a repeated word is fetched once)
    stats = {"forvo": 0, "commons": 0, "tts": 0, "kept": 0}
    missing = set()
    try:
        with zipfile.ZipFile(in_apkg) as z:
            z.extractall(work)
        con = sqlite3.connect(os.path.join(work, "collection.anki2"))
        models = json.loads(con.execute("select models from col").fetchone()[0])
        m = [x for x in models.values() if "WordAudio" in [f["name"] for f in x["flds"]]][0]
        names = [f["name"] for f in m["flds"]]
        i_word, i_pair = names.index("Word"), names.index("Pair")
        i_wa, i_pa = names.index("WordAudio"), names.index("PairAudio")

        media = json.loads(open(os.path.join(work, "media"), encoding="utf-8").read())
        next_idx = max((int(k) for k in media), default=-1) + 1
        name_to_idx = {v: k for k, v in media.items()}

        def ensure_audio(word):
            """Return a [sound:] token for word, fetching/caching as needed."""
            nonlocal next_idx
            if word in cache:
                return cache[word]
            fname = f"la_audio_{slug(word)}.mp3"
            if fname in name_to_idx:                      # already bundled
                cache[word] = f"[sound:{fname}]"
                return cache[word]
            audio, src = get_audio(word)
            if not audio:
                missing.add(word)
                cache[word] = ""
                return ""
            idx = str(next_idx); next_idx += 1
            with open(os.path.join(work, idx), "wb") as fh:
                fh.write(audio)
            media[idx] = fname
            name_to_idx[fname] = idx
            stats[src] += 1
            cache[word] = f"[sound:{fname}]"
            print(f"  + {word} ({src})")
            return cache[word]

        now = int(time.time())
        for nid, flds in con.execute("select id, flds from notes").fetchall():
            parts = flds.split(SEP)
            for i_txt, i_aud in ((i_word, i_wa), (i_pair, i_pa)):
                if "[sound:" in parts[i_aud]:
                    stats["kept"] += 1
                    continue
                parts[i_aud] = ensure_audio(parts[i_txt])
            con.execute("update notes set flds=?, mod=?, usn=-1 where id=?",
                        (SEP.join(parts), now, nid))
            time.sleep(0.15)

        con.commit(); con.close()
        with open(os.path.join(work, "media"), "w", encoding="utf-8") as fh:
            json.dump(media, fh)
        if os.path.exists(out_apkg):
            os.remove(out_apkg)
        with zipfile.ZipFile(out_apkg, "w", zipfile.ZIP_DEFLATED) as z:
            for name in os.listdir(work):
                z.write(os.path.join(work, name), name)

        total = stats["forvo"] + stats["commons"] + stats["tts"]
        print(f"\nWrote {out_apkg}")
        print(f"  audio clips added: {total} "
              f"(forvo: {stats['forvo']}, commons: {stats['commons']}, tts: {stats['tts']}; "
              f"already had: {stats['kept']})")
        if missing:
            print(f"  no recording for {len(missing)}: {', '.join(sorted(missing))}")
        print("Import this .apkg into Anki (updates your existing cards).")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
