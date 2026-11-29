"""Build a self-contained PWA directory for private hosting."""
import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path
from build_private_preview import build

def icon(size):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    pixels = bytearray()
    for y in range(size):
        pixels.append(0)
        for x in range(size):
            a, b = x / size, y / size
            # Stylized open cookbook on forest green.
            gold = (.23 < a < .48 and .34 < b < .68) or (.52 < a < .77 and .34 < b < .68)
            pixels.extend((214,183,128) if gold else (25,46,37))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,2,0,0,0)) + chunk(b"IDAT",zlib.compress(pixels)) + chunk(b"IEND",b"")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    rows=json.loads(a.source.read_text(encoding="utf-8"))
    html=build(rows).replace("<title>",'<link rel="manifest" href="./manifest.webmanifest"><meta name="theme-color" content="#192e25"><link rel="apple-touch-icon" href="./icon-192.png"><title>',1)
    html=html.replace("</html>", """<script>if('serviceWorker' in navigator && location.protocol!=='file:'){navigator.serviceWorker.register('./sw.js').catch(e=>console.warn('Izvanmrežni rad nije dostupan:',e))}</script></html>""")
    manifest={"id":"./","name":"Ninina kuharica","short_name":"Kuharica","lang":"hr","start_url":"./index.html","scope":"./","display":"standalone","background_color":"#f7f2e9","theme_color":"#192e25","icons":[{"src":f"icon-{n}.png","sizes":f"{n}x{n}","type":"image/png","purpose":"any"} for n in (192,512)]}
    (a.output/"index.html").write_text(html,encoding="utf-8")
    (a.output/"manifest.webmanifest").write_text(json.dumps(manifest,ensure_ascii=False),encoding="utf-8")
    for n in (192,512):
        (a.output/f"icon-{n}.png").write_bytes(icon(n))
    version=hashlib.sha256(html.encode()).hexdigest()[:16]
    sw="""const prefix='ninina-'+self.registration.scope+'-';const cache=prefix+'VERSION';
const files=['./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(cache).then(c=>c.addAll(files))));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith(prefix)&&k!==cache).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{if(e.request.method!=='GET'||new URL(e.request.url).origin!==self.location.origin)return;if(e.request.mode==='navigate'&&e.request.url.startsWith(self.registration.scope)){e.respondWith(fetch(new Request(new URL('./index.html',self.registration.scope),{cache:'no-store',credentials:'same-origin'})).then(r=>{if(!r.ok)throw Error('HTTP '+r.status);return r}).catch(()=>caches.open(cache).then(c=>c.match('./index.html')).then(r=>r||Response.error())));return}if(files.some(f=>new URL(f,self.registration.scope).href===e.request.url))e.respondWith(caches.open(cache).then(c=>c.match(e.request)).then(r=>r||fetch(e.request)))});
""".replace("VERSION",version)
    (a.output/"sw.js").write_text(sw,encoding="utf-8")
    print(f"PWA: {len(rows)} recepata; {a.output}")

if __name__=="__main__":
    main()
