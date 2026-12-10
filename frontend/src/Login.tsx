import { useState, type FormEvent } from 'react';
import { Box, Eye, EyeOff, LockKeyhole, ShieldCheck, Moon, Sun } from 'lucide-react';
import { api, validCode, type Session } from './auth';
import type { Theme } from './theme';

export default function Login({shop,theme,toggle,onLogin}:{shop:string;theme:Theme;toggle:()=>void;onLogin:(s:Session)=>void}) {
  const [identifier,setIdentifier]=useState('');
  const [password,setPassword]=useState('');
  const [code,setCode]=useState('');
  const [remember,setRemember]=useState(false);
  const [show,setShow]=useState(false);
  const [help,setHelp]=useState(false);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  async function submit(event:FormEvent) {
    event.preventDefault();
    if(busy || !validCode(code)) return;
    setBusy(true);setError('');
    try { onLogin(await api<Session>('auth/login/','POST',{identifier,password,code,remember})); }
    catch(e) { setError(e instanceof Error ? e.message : 'Connexion impossible.');setCode(''); }
    finally { setBusy(false); }
  }
  return <main className="login-page">
    <button className="icon-button theme-float" aria-label="Changer de thème" onClick={toggle}>{theme==='light'?<Moon/>:<Sun/>}</button>
    <section className="login-card">
      <div className="login-brand"><span className="brand-icon"><Box size={26}/></span><div><strong>QuincaPro</strong><small>BG DIGIT</small></div></div>
      <h1>Connexion</h1><p className="muted">{shop}</p>
      <form className="form-stack" onSubmit={submit}>
        <label>Identifiant ou téléphone<input autoComplete="username" value={identifier} onChange={e=>setIdentifier(e.target.value)} required maxLength={150} placeholder="Votre identifiant"/></label>
        <label>Mot de passe<span className="password-field"><input autoComplete="current-password" type={show?'text':'password'} value={password} onChange={e=>setPassword(e.target.value)} required maxLength={256} placeholder="Votre mot de passe"/><button type="button" className="icon-button" onClick={()=>setShow(!show)} aria-label={show?'Masquer le mot de passe':'Afficher le mot de passe'}>{show?<EyeOff size={19}/>:<Eye size={19}/>}</button></span></label>
        <label>Code de sécurité<input inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} value={code} onChange={e=>setCode(e.target.value.replace(/\D/g,''))} required placeholder="000000"/><small>Code de votre application d'authentification.</small></label>
        <label className="check-label"><input type="checkbox" checked={remember} onChange={e=>setRemember(e.target.checked)}/> Rester connecté sur cet appareil</label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="primary" disabled={busy || !validCode(code)}><LockKeyhole size={18}/>{busy?'Connexion…':'Se connecter'}</button>
      </form>
      <button className="link-button" onClick={()=>setHelp(!help)}>Mot de passe oublié ?</button>
      {help && <p className="muted" role="status">Contactez votre administrateur. Le propriétaire peut réinitialiser son accès depuis un terminal sécurisé.</p>}
      <p className="secure-note"><ShieldCheck size={16}/> Connexion à deux facteurs</p>
    </section>
  </main>;
}
