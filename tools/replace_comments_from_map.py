#!/usr/bin/env python3
"""
Safe replacer: reads a mapping JSON of original->translated comment texts and replaces occurrences
of the comment bodies within files, preserving comment markers and spacing. Creates .bak backups
for changed files.

Usage:
  python3 tools/replace_comments_from_map.py --map translations.json

Mapping format (JSON): [{"file":"src/foo.js","start_line":10,"end_line":10,"orig":"// 原文","translated":"// Translation"}, ...]

This script is conservative: it matches by exact original text snippet and line range.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

parser = argparse.ArgumentParser()
parser.add_argument('--map', required=True, help='JSON mapping file created from extractor + translations')
args = parser.parse_args()

mapping = json.loads(Path(args.map).read_text(encoding='utf-8'))

# group mappings by file
by_file = {}
for item in mapping:
    by_file.setdefault(item['file'], []).append(item)

for relpath, items in by_file.items():
    path = ROOT / relpath
    if not path.exists():
        print('Missing file', relpath)
        continue
    text = path.read_text(encoding='utf-8')
    lines = text.splitlines()
    modified = False
    # sort by descending start_line so replacements don't shift later ranges
    items_sorted = sorted(items, key=lambda x: x['start_line'], reverse=True)
    for it in items_sorted:
        s = it['start_line'] - 1
        e = it['end_line'] - 1
        orig = it['orig']
        translated = it['translated']
        # join the slice and compare
        slice_text = '\n'.join(lines[s:e+1]).strip()
        if slice_text == orig.strip():
            lines[s:e+1] = translated.splitlines()
            modified = True
            print(f'Replaced in {relpath} lines {it["start_line"]}-{it["end_line"]}')
        else:
            print(f'Orig mismatch in {relpath} lines {it["start_line"]}-{it["end_line"]} (skipped)')
    if modified:
        bak = path.with_suffix(path.suffix + '.bak')
        path.rename(bak)
        path.write_text('\n'.join(lines), encoding='utf-8')
        print('Wrote', relpath, 'backup at', bak.name)
