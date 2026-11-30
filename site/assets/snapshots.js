/* Shared per-page snapshot cache. The HTTP cache is still revalidated on fallback. */
(() => {
  const root=new URL('../',document.currentScript.src);
  const names=new Set(['feed','editorial','editorial-index','library','opportunities','research','seen','status','media']);
  const hex=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
  let manifest=null, pending=null, initialized=false;
  const cache=new Map(), inflight=new Map();
  const timeout=()=>globalThis.AbortSignal?.timeout?.(15000);
  async function fetchJson(path,hash){
    const response=await fetch(new URL(path,root),{cache:'no-cache',signal:timeout()});
    if(!response.ok)throw Error('HTTP '+response.status);
    const raw=await response.arrayBuffer();
    if(hash&&globalThis.crypto?.subtle){
      const bytes=new Uint8Array(await crypto.subtle.digest('SHA-256',raw));
      if(Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('')!==hash)throw Error('Snapshot mismatch: '+path);
    }
    return JSON.parse(new TextDecoder().decode(raw));
  }
  function refresh(){
    if(pending)return pending;
    const prior=manifest?.snapshot;
    pending=fetchJson('snapshot.json').then(data=>{
      if(data?.version!==1||!hex(data.snapshot)||!data.files||!data.details||![...names].every(k=>hex(data.files[k]))||!Object.values(data.details).every(hex))throw Error('Invalid snapshot manifest');
      manifest=data;
    }).catch(()=>{manifest=null;}).finally(()=>{
      initialized=true;pending=null;
      if(prior!==manifest?.snapshot){
        for(const k of cache.keys())if(k.startsWith('detail:')&&!Object.values(manifest?.details||{}).includes(k.slice(7)))cache.delete(k);
        window.dispatchEvent(new CustomEvent('nabdh:snapshot',{detail:manifest?.snapshot||null}));
      }
    });
    return pending;
  }
  async function ready(){if(!initialized)await refresh();else if(pending)await pending;}
  async function get(name){
    if(!names.has(name))throw Error('Unknown dataset');
    await ready();
    const hash=manifest?.files[name];
    if(hash&&cache.get(name)?.hash===hash)return cache.get(name).data;
    const key=name+':'+(hash||'fallback');
    if(!inflight.has(key)){
      const request=fetchJson('data/'+name+'.json',hash).then(data=>{
        if(hash&&manifest?.files[name]===hash)cache.set(name,{hash,data});
        return data;
      }).finally(()=>inflight.delete(key));
      inflight.set(key,request);
    }
    return inflight.get(key);
  }
  async function detail(id,url){
    await ready();
    const hash=manifest?.details[id];
    if(!hex(hash))return null;
    const key='detail:'+hash;
    let data=cache.get(key)?.data;
    if(!data){
      if(!inflight.has(key))inflight.set(key,fetchJson('editorial-details/'+hash+'.json',hash).finally(()=>inflight.delete(key)));
      data=await inflight.get(key);
      if(manifest?.details[id]===hash)cache.set(key,{hash,data});
    }
    if(manifest?.details[id]!==hash||data?.version!==1||data.id!==id||data.entry?.url!==url)throw Error('Detail identity mismatch');
    return data.entry;
  }
  window.NabdSnapshots={refresh,get,detail,version:()=>manifest?.snapshot||null,fileVersion:name=>manifest?.files[name]||null};
})();
