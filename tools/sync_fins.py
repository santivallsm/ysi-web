"""Merge the FINS (finished results) block of one app file into another, keeping every result from both.
Use before copying the master app over src/app.html, because the scheduled workflow adds results to src/app.html.
Usage: python3 tools/sync_fins.py <from.html> <into.html>"""
import json, sys
def get(s):
    i = s.find('/*FINS*/const FINS=') + 19; return json.loads(s[i:s.find(';/*FINS*/', i)])
a = open(sys.argv[1], encoding='utf-8').read(); b = open(sys.argv[2], encoding='utf-8').read()
fa, fb = get(a), get(b); n = 0
for lg, d in fa.items():
    for k, v in d.items():
        if k not in fb.setdefault(lg, {}): fb[lg][k] = v; n += 1
i = b.find('/*FINS*/'); j = b.find('/*FINS*/', i + 8) + 8
b = b[:i] + '/*FINS*/const FINS=' + json.dumps(fb, separators=(',', ':'), ensure_ascii=False) + ';/*FINS*/' + b[j:]
open(sys.argv[2], 'w', encoding='utf-8').write(b); print('merged', n, 'results')
