"""Turn crawled Federación match chronologies (cache.json) into goal lists for the app:
/*FGLD*/const FGLD={LG:{"tH-tA":[[minute,'h'|'a',scorer,type,assist]]}};/*FGLD*/  type: ''=normal, 'p'=penalty, 'pp'=own goal.
Usage: python3 -I to_app.py <app.html>"""
import json, os, re, sys
D = os.path.dirname(os.path.abspath(__file__)); app = sys.argv[1]
c = json.load(open(os.path.join(D, 'cache.json')))
MIN = re.compile(r"^(\d+)(?:\+\d+)?'$")
out = {}; bad = 0
for fid, ev in c['ev'].items():
    lg, r, h, a, url = c['fx'][fid]
    if ev.get('none'): continue  # futboltotal has no chronology for this match
    seg = ev.get('raw', '').split('|'); gl = []
    for k, x in enumerate(seg):
        if not x.startswith('¡GOL!'): continue
        team = x[5:].strip(); mn = None
        for y in reversed(seg[max(0, k - 3):k]):
            m = MIN.match(y)
            if m: mn = int(m.group(1)); break
        txt = next((y for y in seg[k + 1:k + 3] if 'anota' in y), '')
        side = 'h' if team == ev['h'] else 'a' if team == ev['a'] else None
        if side is None or mn is None or not txt: bad += 1; continue
        p = txt.split(' anota')[0].strip()
        ty = 'pp' if 'propia puerta' in txt else 'p' if 'penalti' in txt else ''
        am = re.search(r'Asistencia de (.+?)\.?$', txt); gl.append([mn, side, p, ty, am.group(1) if am else ''])
    out.setdefault(lg, {})[f'{h}-{a}'] = gl
s = open(app, encoding='utf-8').read()
blk = '/*FGLD*/const FGLD=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';/*FGLD*/'
if '/*FGLD*/' in s:
    i = s.find('/*FGLD*/'); j = s.find('/*FGLD*/', i + 8) + 8; s = s[:i] + blk + s[j:]
else:
    k = s.find('\n/*FINS*/'); s = s[:k + 1] + blk + '\n' + s[k + 1:]
open(app, 'w', encoding='utf-8').write(s)
print({lg: (len(v), sum(len(g) for g in v.values())) for lg, v in out.items()}, 'unparsed goals', bad)
