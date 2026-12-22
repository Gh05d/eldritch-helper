const V='eh-v2',IMG='eh-img2',SHELL=['./','index.html','cards.json','manifest.webmanifest','icon.svg'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(SHELL)));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==V&&x!==IMG).map(x=>caches.delete(x)))));self.clients.claim()});
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=='GET')return;
  if(u.origin!==location.origin){ // Kartenbilder: einmal laden, dann aus dem Cache
    // Mit CORS ist der Status lesbar, nur geglückte Antworten kommen in den Cache. Klappt CORS nicht: ohne Cache laden.
    e.respondWith(caches.open(IMG).then(c=>c.match(e.request.url).then(r=>r||fetch(e.request.url,{mode:'cors',credentials:'omit'}).then(n=>{if(n.ok)e.waitUntil(c.put(e.request.url,n.clone()));return n},()=>fetch(e.request)))));
    return;
  }
  // App-Dateien: Netz zuerst, offline aus dem Cache
  e.respondWith(fetch(e.request).then(n=>{if(n.ok){const cp=n.clone();caches.open(V).then(c=>c.put(e.request,cp))}return n}).catch(()=>caches.match(e.request,{ignoreSearch:true})));
});
