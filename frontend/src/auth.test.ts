import { describe, expect, it, vi } from 'vitest';
import { api, isOwner, type User } from './auth';
describe('auth', () => {
  it('recognizes the single owner', () => {
    const owner:User={id:1,username:'admin',phone:null,role:'OWNER',permissions:[],active:true};
    expect(isOwner(owner)).toBe(true);
    expect(isOwner(null)).toBe(false);
  });
  it('sends password login without OTP and with CSRF', async () => {
    const fetchMock=vi.fn().mockResolvedValueOnce({ok:true,json:async()=>({csrf:'test'})}).mockResolvedValueOnce({ok:true,json:async()=>({user:{username:'admin'}})});
    vi.stubGlobal('fetch',fetchMock);
    try{
      await api('auth/login/','POST',{identifier:'admin',password:'example'});
      expect(fetchMock).toHaveBeenLastCalledWith('/api/v1/auth/login/',expect.objectContaining({headers:{'X-CSRFToken':'test','Content-Type':'application/json'},body:JSON.stringify({identifier:'admin',password:'example'})}));
    }finally{vi.unstubAllGlobals();}
  });
});
