import { useEffect,useState } from 'react';
import { Box, House, Moon, Sun, ShieldCheck, Users, Settings, LogOut, PanelLeftClose, PanelLeftOpen } from 'lucide-react';
import { resolveTheme,type Theme } from './theme';
import { api,isOwner,type Session } from './auth';
import Login from './Login';
import { ShopPanel,UsersPanel } from './Admin';

function initialTheme():Theme{let saved:string|null=null;try{saved=localStorage.getItem('quincapro-theme');}catch{}return resolveTheme(saved,window.matchMedia('(prefers-color-scheme: dark)').matches);}
type Screen='home'|'users'|'shop';
export default function App(){
  const [theme,setTheme]=useState<Theme>(initialTheme),[session,setSession]=useState<Session|null>(null),[error,setError]=useState(''),[retry,setRetry]=useState(0),[screen,setScreen]=useState<Screen>('home'),[collapsed,setCollapsed]=useState(false),[busy,setBusy]=useState(false);
  useEffect(()=>{document.documentElement.dataset.theme=theme;try{localStorage.setItem('quincapro-theme',theme);}catch{}},[theme]);
  useEffect(()=>{const controller=new AbortController();setError('');api<Session>('auth/session/','GET',undefined,controller.signal).then(s=>{if(!controller.signal.aborted)setSession(s);}).catch(()=>{if(!controller.signal.aborted)setError('Serveur indisponible.');});return()=>controller.abort();},[retry]);
  function toggle(){setTheme(t=>t==='light'?'dark':'light');}
  async function signOut(){if(busy)return;setBusy(true);setError('');try{await api('auth/logout/','POST');setSession(s=>s?{...s,user:null}:null);setScreen('home');}catch{setError('Déconnexion non confirmée. Réessayez.');}finally{setBusy(false);}}
  if(!session)return <main className="login-page"><section className="login-card"><h1>QuincaPro</h1><p role="status">{error||'Connexion au serveur…'}</p>{error&&<button className="primary" onClick={()=>setRetry(n=>n+1)}>Réessayer</button>}</section></main>;
  if(!session.user)return <Login shop={session.shop.name} theme={theme} toggle={toggle} onLogin={s=>{setSession(s);setScreen('home');}}/>;
  const owner=isOwner(session.user);
  const nav=[{id:'home' as Screen,label:'Accueil',Icon:House},...(owner?[{id:'users' as Screen,label:'Utilisateurs',Icon:Users},{id:'shop' as Screen,label:'Paramètres',Icon:Settings}]:[])];
  return <div className={collapsed?'layout collapsed':'layout'}>
    <aside className="sidebar"><a className="brand" href="#accueil" onClick={()=>setScreen('home')}><span className="brand-icon"><Box size={24}/></span><span className="brand-label">QuincaPro<small>BG DIGIT</small></span></a>
      <nav aria-label="Navigation principale">{nav.map(({id,label,Icon})=><button key={id} className={screen===id?'nav-button selected':'nav-button'} aria-current={screen===id?'page':undefined} onClick={()=>setScreen(id)}><Icon size={20}/><span>{label}</span></button>)}</nav>
    </aside>
    <div className="workspace"><header className="topbar"><div className="topbar-title"><button className="icon-button desktop-only" onClick={()=>setCollapsed(!collapsed)} aria-label={collapsed?'Développer le menu':'Réduire le menu'}>{collapsed?<PanelLeftOpen/>:<PanelLeftClose/>}</button><strong>{session.shop.name}</strong></div><div className="topbar-actions"><button className="icon-button" onClick={toggle} aria-label="Changer de thème">{theme==='light'?<Moon size={20}/>:<Sun size={20}/>}</button><button className="icon-button" disabled={busy} onClick={signOut} aria-label="Se déconnecter"><LogOut size={20}/></button></div></header>
    <main id="accueil">{error&&<p className="form-error" role="alert">{error}</p>}
      {screen==='home'&&<><section className="hero"><span className="eyebrow">{owner?'ADMINISTRATEUR':'VENDEUR'}</span><h1>Bienvenue, {session.user.username}</h1><p>{session.shop.slogan||'Achetez. Vendez. Gérez. En toute simplicité.'}</p></section><section className="cards"><article className="card"><span className="tile-icon green"><ShieldCheck/></span><h2>Session sécurisée</h2><p>Authentification à deux facteurs active.</p></article>{owner&&<article className="card"><span className="tile-icon blue"><Users/></span><h2>Équipe</h2><button className="secondary" onClick={()=>setScreen('users')}>Gérer les utilisateurs</button></article>}</section></>}
      {owner&&screen==='users'&&<UsersPanel/>}
      {owner&&screen==='shop'&&<ShopPanel shop={session.shop} onSaved={shop=>setSession(s=>s?{...s,shop}:s)}/>}
      <footer>QuincaPro · BG DIGIT — environnement de développement</footer></main></div></div>
}
