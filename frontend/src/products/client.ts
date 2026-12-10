import type {Session} from '../auth';
export class ProductError extends Error{constructor(message:string,public details:unknown,public status?:number){super(message);}}
function explain(v:unknown):string{
 if(typeof v==='string')return v;
 if(Array.isArray(v))return v.map(explain).join(' · ');
 if(v && typeof v==='object')return Object.entries(v).map(([k,x])=>k+': '+explain(x)).join(' · ');
 return '';
}
export async function request<T>(path:string,method='GET',data?:unknown,signal?:AbortSignal):Promise<T>{
 const headers:Record<string,string>={};
 if(method!=='GET'){
 const session=await fetch('/api/v1/auth/session/',{credentials:'same-origin',cache:'no-store',signal});
 if(!session.ok)throw new Error('Session indisponible.');
 const s:Session=await session.json();
 if(!s.user)throw new Error('Session expirée. Reconnectez-vous.');
 headers['X-CSRFToken']=s.csrf;
 if(!(data instanceof FormData))headers['Content-Type']='application/json';
 }
 const r=await fetch('/api/v1/'+path,{method,headers,credentials:'same-origin',cache:'no-store',signal,body:method==='GET'?undefined:data instanceof FormData?data:JSON.stringify(data)});
 const v=await r.json().catch(()=>null);
 if(!r.ok)throw new ProductError(v?.error??(explain(v)||'Opération impossible.'),v?.rows??v,r.status);
 return v as T;
}
export function errorText(e:unknown){return e instanceof Error?e.message:'Opération impossible.'}
export {explain};
