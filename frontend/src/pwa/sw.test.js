import {describe,it,expect,vi} from 'vitest';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
const source=readFileSync(new URL('../../public/sw.js',import.meta.url),'utf8');
function worker(fetcher=vi.fn(()=>Promise.resolve('network'))){
 const handlers={};
 const cache={addAll:vi.fn(()=>Promise.resolve())};
 const caches={open:vi.fn(()=>Promise.resolve(cache)),keys:vi.fn(()=>Promise.resolve([])),match:vi.fn(()=>Promise.resolve('offline'))};
 const self={location:{origin:'https://shop.example'},addEventListener:(name,fn)=>handlers[name]=fn,skipWaiting:()=>Promise.resolve(),clients:{claim:()=>Promise.resolve()}};
 runInNewContext(source,{self,caches,URL,fetch:fetcher,Response});
 function request(path,method='GET',mode='navigate'){
  const event={request:{url:'https://shop.example'+path,method,mode},respondWith:vi.fn()};
  handlers.fetch(event);return event.respondWith;
 }
 return {handlers,cache,caches,request,fetcher};
}
describe('PWA privacy',()=>{
 it('caches only the public offline page',async()=>{
  const w=worker();let promise;w.handlers.install({waitUntil:p=>promise=p});await promise;
  expect(w.cache.addAll).toHaveBeenCalledWith(['/offline.html']);
 });
 it('never intercepts API requests or writes',()=>{
  const w=worker();expect(w.request('/api/v1/auth/session/')).not.toHaveBeenCalled();
  expect(w.request('/api/v1/sales/','POST')).not.toHaveBeenCalled();
  expect(w.request('/','POST')).not.toHaveBeenCalled();
 });
 it('does not cache application assets or successful navigation',async()=>{
  const w=worker();expect(w.request('/assets/index.js','GET','cors')).not.toHaveBeenCalled();
  const result=w.request('/');expect(await result.mock.calls[0][0]).toBe('network');
  expect(w.caches.match).not.toHaveBeenCalled();
 });
 it('shows public offline fallback only after navigation failure',async()=>{
  const w=worker(vi.fn(()=>Promise.reject(Error('offline'))));
  const r=w.request('/');expect(await r.mock.calls[0][0]).toBe('offline');
  expect(w.caches.match).toHaveBeenCalledWith('/offline.html');
 });
});
