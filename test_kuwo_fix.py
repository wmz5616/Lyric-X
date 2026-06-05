# -*- coding: utf-8 -*-
"""
实际验证修复后的 api_fetchers.py
"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from api_fetchers import get_lrc_kuwo, get_lrc_qq, download_lrc, normalize_text, is_match
import time

def sep(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

# ---- Unit Tests ----
sep("Unit Test: normalize_text")
cases = [
    ("晴天(Live)", "晴天"),
    ("BANG BANG", "BANG BANG"),
    ("IVE(아이브)", "IVE"),
]
for inp, exp in cases:
    result = normalize_text(inp)
    ok = "[OK]" if result == exp.upper() else "[FAIL]"
    print(f"  {ok} '{inp}' -> '{result}' (expect '{exp.upper()}')")

sep("Unit Test: is_match")
match_cases = [
    ("周杰伦", "晴天", "周杰伦", "晴天", True),
    ("IVE", "BANG BANG", "IVE(아이브)", "BANG BANG", True),
    ("周杰伦", "晴天", "周杰伦", "晴天 (KTV版伴奏)", False),
    ("周杰伦", "千里之外", "周杰伦/费玉清", "千里之外", True),
    ("周杰伦", "晴天", "林俊杰", "晴天", False),
]
for ta, ts, aa, asong, exp in match_cases:
    result = is_match(ta, ts, aa, asong)
    ok = "[OK]" if result == exp else "[FAIL]"
    print(f"  {ok} match('{ta}','{ts}', '{aa}','{asong}') = {result} (expect {exp})")

# ---- Kuwo API Test ----
sep("Kuwo API Test")
kuwo_tests = [
    ("周杰伦", "晴天"),
    ("林俊杰", "不为谁而作的歌"),
    ("IVE", "BANG BANG"),
    ("邓紫棋", "光年之外"),
    ("薛之谦", "演员"),
]
kuwo_success = 0
for artist, title in kuwo_tests:
    print(f"\n  -> {artist} - {title}")
    lrc, msg = get_lrc_kuwo(artist, title)
    if lrc:
        lines = lrc.strip().split('\n')[:2]
        print(f"    [OK] {msg}")
        for l in lines:
            print(f"      {l}")
        kuwo_success += 1
    else:
        print(f"    [FAIL] {msg}")
    time.sleep(0.5)
print(f"\n  Kuwo: {kuwo_success}/{len(kuwo_tests)}")

# ---- QQ API Test ----
sep("QQ Music API Test")
qq_tests = [
    ("周杰伦", "晴天"),
    ("IVE", "BANG BANG"),
    ("YOASOBI", "夜に駆ける"),
    ("邓紫棋", "光年之外"),
    ("薛之谦", "演员"),
]
qq_success = 0
for artist, title in qq_tests:
    print(f"\n  -> {artist} - {title}")
    lrc, msg = get_lrc_qq(artist, title)
    if lrc:
        lines = lrc.strip().split('\n')[:2]
        print(f"    [OK] {msg}")
        for l in lines:
            print(f"      {l}")
        qq_success += 1
    else:
        print(f"    [FAIL] {msg}")
    time.sleep(0.5)
print(f"\n  QQ: {qq_success}/{len(qq_tests)}")

# ---- Full Chain Test ----
sep("Full Chain: download_lrc()")
chain_tests = [
    ("晴天", "周杰伦"),
    ("BANG BANG", "IVE"),
    ("光年之外", "邓紫棋"),
]
chain_success = 0
for title, artist in chain_tests:
    print(f"\n  -> {artist} - {title}")
    lrc, source, error = download_lrc(title, artist)
    if lrc:
        lines = lrc.strip().split('\n')[:2]
        print(f"    [OK] Source: {source}")
        for l in lines:
            print(f"      {l}")
        chain_success += 1
    else:
        print(f"    [FAIL] {error}")
    time.sleep(0.5)
print(f"\n  Chain: {chain_success}/{len(chain_tests)}")

# ---- Summary ----
sep("SUMMARY")
print(f"  Kuwo:  {kuwo_success}/{len(kuwo_tests)}")
print(f"  QQ:    {qq_success}/{len(qq_tests)}")
print(f"  Chain: {chain_success}/{len(chain_tests)}")
