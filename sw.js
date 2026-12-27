// Bump V whenever any file changes, so phones fetch the new version.
const V='ski-18',FONT='ski-fonts';
const FILES=['./','index.html','manifest.webmanifest','lib/three.min.js','lib/OrbitControls.js','data/appi.json','data/sz.json','data/geto.json','data/tz.json','data/am.json','data/ok.json','data/status.json','img/appi.jpg','img/sz.jpg','img/geto.jpg','img/tz.jpg','img/am.jpg','img/ok.jpg','icons/apple-touch-icon.png','icons/icon-192.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'})))).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('ski-')&&n!==V&&n!==FONT).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET')return;const u=new URL(e.request.url);
  if(u.origin===location.origin&&u.pathname.endsWith('data/status.json'))e.respondWith(fetch(e.request).then(async n=>{if(n.ok)(await caches.open(V)).put(e.request,n.clone());return n}).catch(()=>caches.open(V).then(c=>c.match(e.request,{ignoreSearch:true}))));
  else if(u.origin===location.origin)e.respondWith(caches.open(V).then(c=>c.match(e.request,{ignoreSearch:true})).then(r=>r||fetch(e.request)));
  else if(/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname))e.respondWith(caches.open(FONT).then(async c=>{const r=await c.match(e.request);if(r)return r;const n=await fetch(e.request);if(n.ok||n.type==='opaque')c.put(e.request,n.clone());return n}));
});
