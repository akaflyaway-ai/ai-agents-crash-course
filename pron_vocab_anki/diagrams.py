#!/usr/bin/env python3
"""Generate inline-SVG articulation diagrams for the pronunciation deck.

Two kinds of diagram, chosen automatically from the card's Sound label:
  * consonants -> a side-view mouth profile showing tongue position + lip shape,
    with a voiced/voiceless badge.
  * vowels     -> the IPA vowel chart (tongue height x backness) with the vowel
    plotted; diphthongs are drawn as an arrow from the start vowel to the end.

`articulation_for(sound_label)` parses the /x/ symbols out of the label and
returns an HTML string (inline SVG) ready to drop into an Anki field. Everything
is self-contained (no network, no external images).
"""
import re

VOICED = set("bdɡvznŋlrwjm") | {"ð", "dʒ"}

# --- consonant articulation presets: tongue shape, lip shape, caption ---------
CONS = {
    "r":  ("curl",  "neutral", "tongue curled back, touching nothing"),
    "l":  ("tipup", "neutral", "tongue tip up behind the teeth"),
    "f":  ("low",   "teethlip", "top teeth on the bottom lip"),
    "p":  ("low",   "closed",  "lips together, then a pop"),
    "b":  ("low",   "closed",  "lips together, then a pop"),
    "v":  ("low",   "teethlip", "top teeth on the bottom lip, buzzing"),
    "w":  ("low",   "round",   "lips rounded, no teeth"),
    "θ":  ("between", "neutral", "tongue tip between the teeth"),
    "ð":  ("between", "neutral", "tongue tip between the teeth, buzzing"),
    "s":  ("ridge", "spread",  "tongue behind the ridge, thin air stream"),
    "t":  ("tipup", "neutral", "tongue tip taps the ridge"),
    "d":  ("tipup", "neutral", "tongue tip taps the ridge"),
    "z":  ("ridge", "spread",  "tongue behind the ridge, buzzing"),
    "ʃ":  ("palate", "round",  "tongue pulled back, lips rounded"),
    "tʃ": ("palate", "round",  "tongue back, quick stop then release"),
    "dʒ": ("palate", "round",  "tongue back, quick stop then release"),
    "j":  ("palate", "spread", "tongue glides from high and front"),
    "n":  ("tipup", "neutral", "tongue tip up; air through the nose"),
    "ŋ":  ("velum", "neutral", "back of tongue up; air through the nose"),
    "ɡ":  ("velum", "neutral", "back of tongue to the soft palate"),
    "k":  ("velum", "neutral", "back of tongue to the soft palate"),
    "m":  ("low",   "closed",  "lips together; air through the nose"),
}

TONGUE = {
    "low":     "M24,96 Q90,90 150,95 Q150,106 90,109 Q30,107 24,101 Z",
    "tipup":   "M24,96 Q30,70 41,65 Q64,82 150,95 Q120,109 30,107 Z",
    "curl":    "M24,99 Q42,97 56,86 Q64,73 69,80 Q86,93 150,96 Q120,109 30,108 Z",
    "between": "M12,82 L30,73 Q92,88 150,95 Q120,109 30,107 Q16,101 12,90 Z",
    "ridge":   "M24,97 Q34,73 45,71 Q72,84 150,95 Q120,109 30,107 Z",
    "palate":  "M24,99 Q58,97 86,66 Q112,81 150,93 Q120,109 30,108 Z",
    "velum":   "M24,100 Q92,101 132,74 Q152,63 160,72 Q162,97 150,101 Q92,110 30,108 Z",
}


def _lips(kind):
    if kind == "closed":
        return '<line x1="10" y1="80" x2="24" y2="80" stroke="#c0504d" stroke-width="5" stroke-linecap="round"/>'
    if kind == "teethlip":
        return ('<rect x="15" y="62" width="8" height="11" rx="2" fill="#fff" stroke="#bbb"/>'
                '<path d="M13,96 Q20,80 24,74" fill="none" stroke="#c0504d" stroke-width="5" stroke-linecap="round"/>')
    if kind == "round":
        return '<ellipse cx="15" cy="80" rx="6" ry="11" fill="none" stroke="#c0504d" stroke-width="4"/>'
    if kind == "spread":
        return ('<line x1="8" y1="70" x2="24" y2="70" stroke="#c0504d" stroke-width="4" stroke-linecap="round"/>'
                '<line x1="8" y1="92" x2="24" y2="92" stroke="#c0504d" stroke-width="4" stroke-linecap="round"/>')
    # neutral
    return ('<path d="M12,68 Q20,64 24,66" fill="none" stroke="#c0504d" stroke-width="4" stroke-linecap="round"/>'
            '<path d="M12,94 Q20,98 24,96" fill="none" stroke="#c0504d" stroke-width="4" stroke-linecap="round"/>')


def mouth_profile(sym):
    tongue, lips, caption = CONS[sym]
    voiced = sym in VOICED or sym in ("ð", "dʒ")
    badge = ('<g><circle cx="176" cy="20" r="12" fill="#2e7d32"/><text x="176" y="24" font-size="10" '
             'fill="#fff" text-anchor="middle">voice</text></g>') if voiced else \
            ('<g><circle cx="176" cy="20" r="12" fill="#9e9e9e"/><text x="176" y="24" font-size="9" '
             'fill="#fff" text-anchor="middle">quiet</text></g>')
    return (
        f'<svg viewBox="0 0 200 150" width="180" height="135" xmlns="http://www.w3.org/2000/svg">'
        f'<path d="M55,8 Q196,8 196,75 Q196,142 55,142 Z" fill="#f7ece5" stroke="#e0c3b4"/>'
        f'<path d="M22,60 Q72,40 122,44 Q162,47 188,56" fill="none" stroke="#caa08e" stroke-width="3"/>'
        f'<path d="M28,60 q7,-9 13,-2" fill="none" stroke="#b98" stroke-width="3"/>'
        f'<rect x="22" y="60" width="7" height="10" fill="#fff" stroke="#ccc"/>'
        f'<rect x="22" y="90" width="7" height="9" fill="#fff" stroke="#ccc"/>'
        f'<path d="{TONGUE[tongue]}" fill="#e88a88" stroke="#cf6f6d" stroke-width="1.5"/>'
        f'{_lips(lips)}{badge}'
        f'<text x="100" y="140" font-size="20" fill="#0a0a0a" text-anchor="middle" font-weight="700">/{sym}/</text>'
        f'</svg>'
        f'<div style="font-size:12px;color:#555;max-width:180px;margin:2px auto 0;">{caption}</div>'
    )


# --- vowel chart -------------------------------------------------------------
# position on the IPA quadrilateral: (backness 0..1 front->back, height 0..1 high->low)
VOWELS = {
    "i": (0.03, 0.03, "spread"), "ɪ": (0.22, 0.18, "spread"),
    "ɛ": (0.20, 0.55, "neutral"), "æ": (0.26, 0.92, "open"),
    "ɑ": (0.90, 0.97, "open"), "ʌ": (0.62, 0.62, "neutral"),
    "ɔ": (0.95, 0.72, "round"), "ʊ": (0.78, 0.22, "round"),
    "u": (0.97, 0.05, "round"), "ɝ": (0.55, 0.50, "neutral"),
    "ə": (0.50, 0.50, "neutral"),
}
DIPH = {
    "eɪ": ((0.25, 0.45), (0.22, 0.18)), "aɪ": ((0.45, 0.95), (0.22, 0.18)),
    "ɔɪ": ((0.95, 0.72), (0.22, 0.18)), "aʊ": ((0.45, 0.95), (0.78, 0.22)),
    "oʊ": ((0.80, 0.50), (0.85, 0.20)),
    "ɪr": ((0.22, 0.18), (0.55, 0.50)), "ɛr": ((0.20, 0.55), (0.55, 0.50)),
    "ʊr": ((0.78, 0.22), (0.55, 0.50)),
}
_PAL = ["#2f6db0", "#c0504d", "#2e7d32", "#8e44ad"]


def _xy(b, t):
    left = 34 + 30 * t
    right = 188 - 40 * t
    y = 24 + 104 * t
    return left + (right - left) * b, y


def _norm_vowel(sym):
    return sym.replace("ː", "")


def vowel_chart(syms):
    dots, arrows, i = [], [], 0
    for raw in syms:
        color = _PAL[i % len(_PAL)]; i += 1
        if raw in DIPH:
            (b1, t1), (b2, t2) = DIPH[raw]
            x1, y1 = _xy(b1, t1); x2, y2 = _xy(b2, t2)
            arrows.append(
                f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{color}" '
                f'stroke-width="3" marker-end="url(#ar)"/>'
                f'<circle cx="{x1:.0f}" cy="{y1:.0f}" r="4" fill="{color}"/>'
                f'<text x="{x1:.0f}" y="{y1-7:.0f}" font-size="13" fill="{color}" text-anchor="middle" '
                f'font-weight="700">{raw}</text>')
            continue
        nb = _norm_vowel(raw)
        if nb not in VOWELS:
            continue
        b, t, _ = VOWELS[nb]
        x, y = _xy(b, t)
        dots.append(
            f'<circle cx="{x:.0f}" cy="{y:.0f}" r="6" fill="{color}"/>'
            f'<text x="{x:.0f}" y="{y-9:.0f}" font-size="15" fill="{color}" text-anchor="middle" '
            f'font-weight="700">{raw}</text>')
    grid = (
        '<polygon points="34,24 188,24 148,128 64,128" fill="#fbfbfd" stroke="#bbb" stroke-width="1.5"/>'
        '<text x="30" y="18" font-size="10" fill="#999" text-anchor="end">front</text>'
        '<text x="192" y="18" font-size="10" fill="#999">back</text>'
        '<text x="18" y="30" font-size="10" fill="#999">high</text>'
        '<text x="18" y="126" font-size="10" fill="#999">low</text>')
    return (
        '<svg viewBox="0 0 210 145" width="205" height="140" xmlns="http://www.w3.org/2000/svg">'
        '<defs><marker id="ar" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">'
        '<path d="M0,0 L6,3 L0,6 Z" fill="#333"/></marker></defs>'
        f'{grid}{"".join(arrows)}{"".join(dots)}'
        '<text x="105" y="142" font-size="11" fill="#888" text-anchor="middle">tongue position (IPA vowel chart)</text>'
        '</svg>')


def articulation_for(sound_label):
    """Return an HTML/SVG block for a card, chosen from its Sound label."""
    syms = re.findall(r"/([^/]+)/", sound_label)
    vowelish = [s for s in syms if s in DIPH or _norm_vowel(s) in VOWELS]
    if vowelish:
        return f'<div class="artic-wrap">{vowel_chart(vowelish)}</div>'
    blocks = "".join(
        f'<div style="display:inline-block;vertical-align:top;margin:4px 6px;text-align:center;">{mouth_profile(s)}</div>'
        for s in syms if s in CONS)
    return f'<div class="artic-wrap">{blocks}</div>' if blocks else ""


if __name__ == "__main__":
    for lbl in ["R vs L — /r/ vs /l/", "TH (voiceless) — /θ/ vs /s/",
                "Long vs short E — /iː/ vs /ɪ/", "Diphthong /aɪ/ — glide a→ɪ",
                "Vowel /uː/ — as in 'blue'", "Final G vs K — /ɡ/ vs /k/"]:
        out = articulation_for(lbl)
        print(lbl, "->", "OK" if "<svg" in out else "EMPTY", len(out), "chars")
