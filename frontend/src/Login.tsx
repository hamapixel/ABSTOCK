import { useState, type FormEvent } from 'react';
import { Box, Eye, EyeOff, LockKeyhole, ShieldCheck, Moon, Sun, UserRound, ArrowRight } from 'lucide-react';
import { api, type Session } from './auth';
import type { Theme } from './theme';

export default function Login({shop,theme,toggle,onLogin}:{shop:string;theme:Theme;toggle:()=>void;onLogin:(s:Session)=>void}) {
  const [logoFailed,setLogoFailed]=useState(false);
  const [identifier,setIdentifier]=useState('');
  const [password,setPassword]=useState('');
  const [remember,setRemember]=useState(false);
  const [show,setShow]=useState(false);
  const [help,setHelp]=useState(false);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  async function submit(event:FormEvent) {
    event.preventDefault();
    if(busy) return;
    setBusy(true);setError('');
    try { onLogin(await api<Session>('auth/login/','POST',{identifier,password,remember})); }
    catch(e) { setError(e instanceof Error ? e.message : 'Connexion impossible.'); }
    finally { setBusy(false); }
  }
  return <main className="login-page">
    <button className="icon-button theme-float" aria-label="Changer de thème" onClick={toggle}>{theme==='light'?<Moon/>:<Sun/>}</button>
    <section className="login-card">
      <header className="login-identity">
        <div className="login-company-logo">{logoFailed?<span className="brand-icon"><Box size={30}/></span>:<img src="/api/v1/auth/logo/" alt="" onError={()=>setLogoFailed(true)} width={88} height={72}/>}</div>
        <strong className="login-company-name">{shop||'QuincaPro'}</strong>
      </header>
      <h1>Connexion</h1>
      <form className="form-stack login-form" onSubmit={submit}>
        <label htmlFor="login-identifier">Identifiant ou téléphone
          <span className="login-input-wrap"><UserRound size={19} aria-hidden="true"/><input id="login-identifier" name="identifier" autoComplete="username" value={identifier} onChange={e=>setIdentifier(e.target.value)} required maxLength={150} placeholder="Votre identifiant"/></span>
        </label>
        <label htmlFor="login-password">Mot de passe</label>
        <div className="login-input-wrap login-password-wrap"><LockKeyhole size={19} aria-hidden="true"/><input id="login-password" name="password" autoComplete="current-password" type={show?'text':'password'} value={password} onChange={e=>setPassword(e.target.value)} required maxLength={256} placeholder="Votre mot de passe"/><button type="button" className="login-password-toggle" onClick={()=>setShow(v=>!v)} aria-label={show?'Masquer le mot de passe':'Afficher le mot de passe'} aria-pressed={show}>{show?<EyeOff size={19}/>:<Eye size={19}/>}</button></div>
        <div className="login-options"><label className="check-label"><input type="checkbox" checked={remember} onChange={e=>setRemember(e.target.checked)}/> Rester connecté</label><button type="button" className="link-button" aria-expanded={help} onClick={()=>setHelp(v=>!v)}>Mot de passe oublié ?</button></div>
        {help && <p className="muted login-help" role="status">Réinitialisez votre mot de passe depuis le terminal sécurisé de votre installation.</p>}
        {error && <p className="form-error" role="alert">{error}</p>}
        <button type="submit" className="primary login-submit" disabled={busy}>{busy?'Connexion…':'Se connecter'}<ArrowRight size={18} aria-hidden="true"/></button>
      </form>
      <div className="login-footer"><span><ShieldCheck size={15} aria-hidden="true"/> Accès privé</span><span>QuincaPro · BG DIGIT</span></div>
    </section>
  </main>;
}
