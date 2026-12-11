"""Builds the website (site/) from src/app.html.
Run: BASE_URL=https://<user>.github.io/ysi python3 tools/build_web.py"""
import re, time, os
BASE=os.environ.get('BASE_URL','').rstrip('/')+'/' if os.environ.get('BASE_URL') else ''  # e.g. BASE_URL=https://ysi.example.com
HERE=os.path.dirname(os.path.abspath(__file__)); SRC=os.path.join(HERE,'..','src','app.html'); OUT=os.path.join(HERE,'..','site')+'/'
s=open(SRC,encoding='utf-8').read()
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:80],s.count(a)); s=s.replace(a,b)
# self-hosted fonts instead of Google Fonts
s=re.sub(r'<link rel="preconnect"[^>]*>','',s)
s=re.sub(r'<link href="https://fonts\.googleapis\.com[^"]*" rel="stylesheet">','',s)
ff=''.join(f"@font-face{{font-family:'{fam}';font-style:normal;font-weight:{w};font-display:swap;src:url(fonts/{f}-latin-{w}-normal.woff2) format('woff2')}}"
           for fam,f,ws in [('Barlow','barlow',(500,600,700)),('Barlow Condensed','barlow-condensed',(600,700,800))] for w in ws)
s=re.sub(r'<meta name="claude:search"[^>]*>','',s)
desc="Pronostica les jornades que falten de Primera, Segunda i Federació, i mira on acaba el teu equip. / Pronostica las jornadas que faltan y mira dónde acaba tu equipo."
head=f'''<meta name="description" content="{desc}">
<meta name="theme-color" content="#000000">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="favicon.ico" sizes="32x32"><link rel="icon" type="image/png" href="icons/favicon-48.png">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent"><meta name="apple-mobile-web-app-title" content="¿Y si...?">
<meta property="og:type" content="website"><meta property="og:title" content="¿Y si...?">
<meta property="og:description" content="Pronostica las jornadas que faltan y mira dónde acaba tu equipo.">
<meta property="og:image" content="{BASE}og-image.jpg">{f'<meta property="og:url" content="{BASE}">' if BASE else ''}<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preload" href="fonts/barlow-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="fonts/barlow-condensed-latin-800-normal.woff2" as="font" type="font/woff2" crossorigin>
<style>{ff}</style>
'''
rep('<title>¿Y si...?</title>','<title>¿Y si...?</title>\n'+head)
ver=time.strftime('%Y%m%d%H%M')
sw_reg=f"<script>if('serviceWorker' in navigator&&location.protocol.startsWith('http'))addEventListener('load',()=>navigator.serviceWorker.register('sw.js?v={ver}'))</script>"
i=s.rfind('</body>'); s=s[:i]+sw_reg+'\n'+s[i:]
# Cloudflare Web Analytics (anonymous, no cookies) - token from santi's Cloudflare account, 11 Dec 2026
CF_TOKEN='b764ba1bb1ce48a78d563d6af3c8e80d'
cf=f"""<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{"token": "{CF_TOKEN}"}}'></script>"""
i=s.rfind('</body>'); s=s[:i]+cf+'\n'+s[i:]
open(OUT+'index.html','w',encoding='utf-8').write(s)
files=['./','index.html','manifest.webmanifest','favicon.ico','og-image.jpg']+['icons/'+f for f in sorted(os.listdir(OUT+'icons'))]+['fonts/'+f for f in sorted(os.listdir(OUT+'fonts'))]
open(OUT+'sw.js','w').write(f"""// ¿Y si...? service worker · {ver}
const C='ysi-{ver}',F={files!r};
self.addEventListener('install',e=>{{e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting()))}});
self.addEventListener('activate',e=>{{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))}});
self.addEventListener('fetch',e=>{{const r=e.request;if(r.method!=='GET'||new URL(r.url).origin!==location.origin)return;
  if(r.mode==='navigate'||r.url.endsWith('index.html')){{e.respondWith(fetch(r).then(x=>{{const y=x.clone();caches.open(C).then(c=>c.put(r,y));return x}}).catch(()=>caches.match(r).then(x=>x||caches.match('index.html'))));return}}
  e.respondWith(caches.match(r).then(x=>x||fetch(r)))}});
""")
open(OUT+'manifest.webmanifest','w',encoding='utf-8').write('''{
  "name": "¿Y si...?",
  "short_name": "¿Y si...?",
  "description": "Pronostica las jornadas que faltan y mira dónde acaba tu equipo.",
  "start_url": "./",
  "scope": "./",
  "display": "standalone",
  "orientation": "portrait",
  "background_color": "#000000",
  "theme_color": "#000000",
  "lang": "ca",
  "icons": [
    {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
    {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
    {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}
  ]
}
''')
open(OUT+'robots.txt','w').write('User-agent: *\nAllow: /\n')
ESTAT=(os.environ.get('ESTAT') or (open(os.path.join(HERE,'..','ESTAT')).read() if os.path.exists(os.path.join(HERE,'..','ESTAT')) else 'oberta')).strip().lower()
if ESTAT=='tancada':
    open(OUT+'index.html','w',encoding='utf-8').write(open(os.path.join(HERE,'tancat.html'),encoding='utf-8').read())
    open(OUT+'robots.txt','w').write('User-agent: *\nDisallow: /\n')
print('built',ver,len(s),'estat:',ESTAT)
