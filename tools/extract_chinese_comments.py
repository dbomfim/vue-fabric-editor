#!/usr/bin/env python3
import os
import re
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / 'comments_extracted.json'

# file extensions to scan
EXTS = ['.ts', '.js', '.jsx', '.tsx', '.vue', '.css', '.less', '.scss', '.html', '.md', '.py', '.sh', '.yml', '.yaml', '.java', '.kt', '.sql']

# regex patterns for comment types
PATTERNS = [
    (re.compile(r'//.*'), 'line_cpp'),
    (re.compile(r'/\*[\s\S]*?\*/'), 'block_c'),
    (re.compile(r'<!--([\s\S]*?)-->'), 'html_comment'),
    (re.compile(r'(?m)^\s*#.*'), 'line_hash'),
    (re.compile(r'(?m)^\s*--.*'), 'line_sql')
]

# Chinese detection
CHINESE_RE = re.compile(r'[\u4e00-\u9fff\u3002\uff1f\uff0c\uff1a\uff01\u3001]')

results = []

for dirpath, dirnames, filenames in os.walk(ROOT):
    # skip node_modules, .git, dist, build
    if any(part in ('node_modules', '.git', 'dist', 'build') for part in Path(dirpath).parts):
        continue
    for fn in filenames:
        path = Path(dirpath) / fn
        if path.suffix.lower() not in EXTS:
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except Exception:
            try:
                text = path.read_text(encoding='latin-1')
            except Exception:
                continue
        file_results = []
        for patt, ptype in PATTERNS:
            for m in patt.finditer(text):
                comment = m.group(0)
                if CHINESE_RE.search(comment):
                    # compute line numbers
                    start_line = text.count('\n', 0, m.start()) + 1
                    end_line = text.count('\n', 0, m.end()) + 1
                    file_results.append({
                        'type': ptype,
                        'start_line': start_line,
                        'end_line': end_line,
                        'text': comment.strip()
                    })
        if file_results:
            results.append({
                'file': str(path.relative_to(ROOT)),
                'matches': file_results
            })

summary = {
    'root': str(ROOT),
    'total_files': len(results),
    'total_comment_matches': sum(len(r['matches']) for r in results),
    'files': results
}

OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2))
print(f'Wrote {OUT}')
