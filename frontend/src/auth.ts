export type User = { id:number; username:string; phone:string|null; role:'OWNER'|'SELLER'; permissions:string[]; active:boolean };
export type Shop = {name:string; phone?:string; address?:string; email?:string; nif?:string; rccm?:string; slogan?:string};
export type Session = {user:User|null; shop:Shop; csrf:string};
export type UserPage = {results:User[]; permissions:Record<string,string>; page:number; pages:number; count:number};
export function isOwner(user: User | null): boolean { return user?.role === 'OWNER'; }
export function validCode(code:string): boolean { return /^[0-9]{6}$/.test(code); }
export async function api<T>(path:string, method='GET', data?:unknown, signal?:AbortSignal):Promise<T> {
  const headers:Record<string,string> = {};
  if (method !== 'GET') {
    const session = await api<Session>('auth/session/', 'GET', undefined, signal);
    headers['X-CSRFToken'] = session.csrf;
    headers['Content-Type'] = 'application/json';
  }
  const response = await fetch('/api/v1/' + path, {method, headers, credentials:'same-origin', cache:'no-store', signal,
    body: method === 'GET' ? undefined : JSON.stringify(data ?? {})});
  const payload = await response.json().catch(() => null);
  if (!response.ok) throw new Error(payload?.error ?? 'Service indisponible. Réessayez.');
  return payload as T;
}
