#!/usr/bin/env python3
"""Build the translated pages of wimbleway.com.

Reads site/index.html (English, the page everyone edits) and i18n/strings.py, and writes
site/<code>/index.html for every other language. Runs on every deploy (GitHub Actions),
so English edits flow into the language pages automatically; English text that has no
translation yet simply stays English and is listed in the report below.

Usage: python3 tools/build_i18n.py            (standard library only)
"""
import html
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("strings", os.path.join(HERE, "i18n", "strings.py"))
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)

SRC = os.path.join(HERE, "site", "index.html")
BASE = "https://wimbleway.com/"
# English that is meant to stay English on every page.
KEEP = {"Ready, steady,", "WONDER!", "YouTube", "@Wimbleway", "wimbleway.productions@gmail.com", "×", "Wimbleway",
        "Finn", "Bumble", "Lumi", "Toto", "Close", "en_US", "width=device-width, initial-scale=1"}
KEEP |= {name for _, name, *_ in S.LANGS} | {c for _, _, c, *_ in S.LANGS}
BLOCK = re.compile(r"(<script\b.*?</script>|<style\b.*?</style>)", re.S)
TEXT = re.compile(r">([^<>]+)<")
ATTR = re.compile(r'(\s(?:alt|aria-label|title|content)=")([^"]*)(")')
PATH = re.compile(r'(\s(?:src|href|srcset|imagesrcset)=")([^"]*)(")')


def esc_text(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def esc_attr(s):
    return esc_text(s).replace('"', "&quot;")


def expand(tr):
    """Add the strings that are built from a pattern (Say hi to Finn, coloring-page labels)."""
    d = dict(tr)
    if S.SAY_HI in tr:
        for n in S.NAMES:
            d[S.SAY_HI.format(n=n)] = tr[S.SAY_HI].format(n=tr.get(n, n))
    if S.COLOR_ARIA in tr:
        for t in S.COLOR_TITLES:
            d[S.COLOR_ARIA.format(t=t)] = tr[S.COLOR_ARIA].format(t=tr.get(t, t))
    d.pop(S.SAY_HI, None)
    d.pop(S.COLOR_ARIA, None)
    return d


def outside_blocks(src, fn):
    """Apply fn to the page, leaving <script> and <style> blocks untouched."""
    parts = BLOCK.split(src)
    return "".join(p if i % 2 else fn(p) for i, p in enumerate(parts))


def english_strings(src):
    found = set()

    def grab(part):
        for m in TEXT.finditer(part):
            t = html.unescape(m.group(1).strip())
            if t:
                found.add(t)
        for m in ATTR.finditer(part):
            t = html.unescape(m.group(2).strip())
            if t:
                found.add(t)
        return part

    outside_blocks(src, grab)
    return found


def translate(src, d, missing):
    def text(m):
        raw = m.group(1)
        key = html.unescape(raw.strip())
        if not key:
            return m.group(0)
        if key in d:
            lead = raw[: len(raw) - len(raw.lstrip())]
            trail = raw[len(raw.rstrip()):]
            return ">" + lead + esc_text(d[key]) + trail + "<"
        if key not in KEEP and not key.isdigit():
            missing.add(key)
        return m.group(0)

    def attr(m):
        key = html.unescape(m.group(2).strip())
        if key in d:
            return m.group(1) + esc_attr(d[key]) + m.group(3)
        if key and key not in KEEP and not key.startswith(("http", "#")) and "/" not in key:
            missing.add(key)
        return m.group(0)

    def path(m):
        v = re.sub(r"(^|,\s*)((?:img|sfx|coloring|pins)/)", r"\1../\2", m.group(2))
        return m.group(1) + v + m.group(3)

    def fn(part):
        return PATH.sub(path, ATTR.sub(attr, TEXT.sub(text, part)))

    return outside_blocks(src, fn)


def main():
    en = open(SRC, encoding="utf-8").read()
    js_en = json.loads(re.search(r'<script type="application/json" id="i18n">(.*?)</script>', en, re.S).group(1))
    on_page = english_strings(en)
    ok = True
    for code, native, short, html_lang, locale, og_locale, rtl in S.LANGS:
        if code == "en":
            continue
        d = expand(S.T[code])
        missing = set()
        out = translate(en, d, missing)
        # <html>, canonical, og:url, og:locale
        dir_attr = ' dir="rtl"' if rtl else ""
        out = out.replace('<html lang="en">', f'<html lang="{html_lang}"{dir_attr} data-root="../">', 1)
        out = out.replace('<link rel="canonical" href="https://wimbleway.com/">', f'<link rel="canonical" href="{BASE}{code}/">', 1)
        out = out.replace('<meta property="og:url" content="https://wimbleway.com/">', f'<meta property="og:url" content="{BASE}{code}/">', 1)
        out = out.replace('<meta property="og:locale" content="en_US">', f'<meta property="og:locale" content="{og_locale}">', 1)
        # language menu
        out = out.replace('<span class="code">EN</span>', f'<span class="code">{short}</span>', 1)
        out = out.replace('<option value="en" selected>', '<option value="en">', 1)
        out = out.replace(f'<option value="{code}">', f'<option value="{code}" selected>', 1)
        # strings the page script shows
        js = dict(js_en)
        js.update(S.JS[code])
        js.update({"lang": code, "locale": locale})
        blob = json.dumps(js, ensure_ascii=False).replace("</", "<\\/")
        out = re.sub(r'(<script type="application/json" id="i18n">).*?(</script>)', lambda m: m.group(1) + blob + m.group(2), out, count=1, flags=re.S)
        os.makedirs(os.path.join(HERE, "site", code), exist_ok=True)
        with open(os.path.join(HERE, "site", code, "index.html"), "w", encoding="utf-8") as f:
            f.write(out)
        unused = sorted(k for k in d if k not in on_page)
        print(f"{code}: written site/{code}/index.html", end="")
        if missing:
            print(f" · {len(missing)} English string(s) without a translation:")
            for k in sorted(missing):
                print(f"    - {k}")
        else:
            print(" · fully translated")
        if unused:
            print(f"    ({len(unused)} translation(s) no longer on the English page, e.g. {unused[0][:60]!r})")
        for k in ("soundOn", "soundOnTap", "rbText", "rbFact"):
            if k not in S.JS[code]:
                ok = False
                print(f"    ! missing script string {k}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
