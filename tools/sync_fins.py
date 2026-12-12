"""Merge the FINS (finished results) and KO (kickoff times) blocks of one app file into another.
FINS keeps every result from both; KO takes the 'from' value when both have one (it is the newer crawl).
Use before copying the master app over src/app.html, because the scheduled workflow adds results to src/app.html.
Usage: python3 tools/sync_fins.py <from.html> <into.html>"""
import json, sys
def get(s, name):
    tag = f'/*{name}*/const {name}='; i = s.find(tag)
    if i < 0: return None
    i += len(tag); return json.loads(s[i:s.find(f';/*{name}*/', i)])
def put(s, name, d):
    blk = f'/*{name}*/const {name}=' + json.dumps(d, separators=(',', ':'), ensure_ascii=False) + f';/*{name}*/'
    i = s.find(f'/*{name}*/')
    if i < 0: i = s.find('/*FINS*/'); return s[:i] + blk + '\n' + s[i:]
    j = s.find(f'/*{name}*/', i + len(name) + 4) + len(name) + 4
    return s[:i] + blk + s[j:]
a = open(sys.argv[1], encoding='utf-8').read(); b = open(sys.argv[2], encoding='utf-8').read()
fa, fb = get(a, 'FINS'), get(b, 'FINS'); n = 0
for lg, d in fa.items():
    for k, v in d.items():
        if k not in fb.setdefault(lg, {}): fb[lg][k] = v; n += 1
b = put(b, 'FINS', fb)
ka, kb = get(a, 'KO') or {}, get(b, 'KO') or {}; nk = 0
for lg, d in ka.items():
    for k, v in d.items():
        if kb.setdefault(lg, {}).get(k) != v: kb[lg][k] = v; nk += 1
if ka or kb: b = put(b, 'KO', kb)
open(sys.argv[2], 'w', encoding='utf-8').write(b); print('merged', n, 'results ·', nk, 'kickoffs')
