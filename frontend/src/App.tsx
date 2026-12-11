import { useEffect,useState,lazy,Suspense } from 'react';
import { Box, Package, Warehouse, ShoppingCart, FileText, Wallet, House, Moon, Sun, Settings, LogOut, PanelLeftClose, PanelLeftOpen, Truck, ReceiptText, Menu, X, ChartNoAxesCombined, Banknote } from 'lucide-react';
import { resolveTheme,type Theme } from './theme';
import { api,type Session } from './auth';
import Login from './Login';
import Install from './pwa/Install';
const Products=lazy(()=>import('./products/Products'));
const Stock=lazy(()=>import('./stock/Stock'));
const MovementForm=lazy(()=>import('./stock/MovementForm'));
import type {Movement} from './stock/types';
const POS=lazy(()=>import('./pos/POS'));
const Documents=lazy(()=>import('./documents/Documents'));
const Branding=lazy(()=>import('./documents/Branding'));
const Receivables=lazy(()=>import('./receivables/Receivables'));
const Finance=lazy(()=>import('./finance/Finance'));
const Dashboard=lazy(()=>import('./dashboard/Dashboard'));
const Versements=lazy(()=>import('./versements/Versements'));
const OfferForm=lazy(()=>import('./documents/OfferForm'));
import type {Doc} from './documents/types';
import { ShopPanel } from './Admin';
const Backups=lazy(()=>import('./backups/Backups'));

function initialTheme():Theme{let saved:string|null=null;try{saved=localStorage.getItem('quincapro-theme');}catch{}return resolveTheme(saved,window.matchMedia('(prefers-color-scheme: dark)').matches);}
type Screen='home'|'shop'|'products'|'stock'|'pos'|'documents'|'receivables'|'sales'|'purchases'|'finance'|'versements';
export default function App(){return <Suspense fallback={<main className="login-page"><section className="login-card"><p role="status">Chargement…</p></section></main>}><Application/></Suspense>}
function Application(){
  const [theme,setTheme]=useState<Theme>(initialTheme),[session,setSession]=useState<Session|null>(null),[error,setError]=useState(''),[retry,setRetry]=useState(0),[screen,setScreen]=useState<Screen>(()=>window.location.hash==='#pos'?'pos':'home'),[collapsed,setCollapsed]=useState(false),[busy,setBusy]=useState(false);
  const [mobileMenu,setMobileMenu]=useState(false);
  const [stockNotices,setStockNotices]=useState(false);
  const [receiving,setReceiving]=useState(false),[received,setReceived]=useState<Movement|null>(null);
  const [offer,setOffer]=useState<'QUOTE'|'PROFORMA'|null>(null),[issuedDoc,setIssuedDoc]=useState<Doc|null>(null);
  useEffect(()=>{document.documentElement.dataset.theme=theme;try{localStorage.setItem('quincapro-theme',theme);}catch{}},[theme]);
  useEffect(()=>{const controller=new AbortController();setError('');api<Session>('auth/session/','GET',undefined,controller.signal).then(s=>{if(!controller.signal.aborted)setSession(s);}).catch(()=>{if(!controller.signal.aborted)setError('Serveur indisponible.');});return()=>controller.abort();},[retry]);
  useEffect(()=>{if(session?.user){if(screen==='pos')window.history.replaceState(null,'','#pos');else if(window.location.hash==='#pos')window.history.replaceState(null,'','#accueil');}},[screen,session?.user]);
  useEffect(()=>{if(!mobileMenu)return;const close=(e:KeyboardEvent)=>{if(e.key==='Escape')setMobileMenu(false);};window.addEventListener('keydown',close);return()=>window.removeEventListener('keydown',close);},[mobileMenu]);
  function navigate(id:Screen){setStockNotices(false);setMobileMenu(false);setIssuedDoc(null);setReceived(null);setReceiving(false);setOffer(null);setScreen(id);}
  function toggle(){setTheme(t=>t==='light'?'dark':'light');}
  async function signOut(){if(busy)return;setBusy(true);setError('');try{await api('auth/logout/','POST');setSession(s=>s?{...s,user:null}:null);navigate('home');}catch{setError('Déconnexion non confirmée. Réessayez.');}finally{setBusy(false);}}
  if(!session)return <main className="login-page"><section className="login-card"><h1>QuincaPro</h1><p role="status">{error||'Connexion au serveur…'}</p>{error&&<button className="primary" onClick={()=>setRetry(n=>n+1)}>Réessayer</button>}</section></main>;
  if(!session.user)return <Login shop={session.shop.name} theme={theme} toggle={toggle} onLogin={s=>{setSession(s);setScreen(window.location.hash==='#pos'?'pos':'home');}}/>;
  if(screen==='pos')return <POS key={session.user.id} ownerId={session.user.id} shop={session.shop} theme={theme} onTheme={toggle} onExit={()=>setScreen('home')}/>;
  if(screen==='documents'&&offer)return <OfferForm key={offer} kind={offer} shopName={session.shop.name} theme={theme} onTheme={toggle} onBack={()=>setOffer(null)} onDone={d=>{setIssuedDoc(d);setOffer(null);}}/>;
  if((screen==='stock'||screen==='purchases')&&receiving)return <div className="pos-shell"><header className="pos-header"><div className="pos-brand"><span className="brand-icon"><Warehouse size={22}/></span><div><strong>{session.shop.name}</strong><small>APPROVISIONNEMENT</small></div></div><button className="icon-button" onClick={toggle} aria-label="Changer de thème">{theme==='light'?<Moon size={20}/>:<Sun size={20}/>}</button></header><main className="pos-main products-page"><MovementForm kind="IN" onCancel={()=>setReceiving(false)} onDone={m=>{setReceived(m);setReceiving(false);setScreen(m.reason==='ACHAT'?'purchases':'stock');}}/></main></div>;
  const nav=[{id:'home' as Screen,label:'Accueil',Icon:House},{id:'products' as Screen,label:'Produits',Icon:Package},{id:'stock' as Screen,label:'Stock',Icon:Warehouse},{id:'purchases' as Screen,label:'Achats',Icon:Truck},{id:'pos' as Screen,label:'Vendre',Icon:ShoppingCart},{id:'sales' as Screen,label:'Ventes',Icon:ReceiptText},{id:'versements' as Screen,label:'Versements',Icon:Banknote},{id:'documents' as Screen,label:'Documents',Icon:FileText},{id:'receivables' as Screen,label:'Débiteurs',Icon:Wallet},{id:'finance' as Screen,label:'Finances',Icon:ChartNoAxesCombined},{id:'shop' as Screen,label:'Paramètres',Icon:Settings}];
  const quick=['home','pos','sales','purchases'];
  const navButton=({id,label,Icon}:typeof nav[number],mobile=false)=><button key={id} className={screen===id?'nav-button selected':'nav-button'} aria-current={screen===id?'page':undefined} aria-label={label} title={label} onClick={()=>navigate(id)}><Icon size={20}/><span>{mobile&&id==='purchases'?'Achats':label}</span></button>;
  return <div className={collapsed?'layout collapsed':'layout'}>
    <aside className="sidebar"><a className="brand" href="#accueil" onClick={()=>navigate('home')}><span className="brand-icon"><Box size={24}/></span><span className="brand-label">QuincaPro<small>BG DIGIT</small></span></a>
      <nav className="desktop-nav" aria-label="Navigation principale">{nav.map(item=>navButton(item))}</nav><nav className="mobile-quick-nav" aria-label="Accès rapides">{nav.filter(item=>quick.includes(item.id)).map(item=>navButton(item,true))}<button className={'nav-button'+(!quick.includes(screen)?' selected':'')} aria-label="Tous les menus" aria-expanded={mobileMenu} aria-controls="mobile-all-nav" onClick={()=>setMobileMenu(v=>!v)}>{mobileMenu?<X size={20}/>:<Menu size={20}/>}<span>Menu</span></button></nav>{mobileMenu&&<><button type="button" className="mobile-menu-backdrop" aria-label="Fermer le menu" onClick={()=>setMobileMenu(false)}/><nav id="mobile-all-nav" className="mobile-all-nav" aria-label="Tous les modules">{nav.map(item=>navButton(item))}</nav></>}
    </aside>
    <div className="workspace"><header className="topbar"><div className="topbar-title"><button className="icon-button desktop-only" onClick={()=>setCollapsed(!collapsed)} aria-label={collapsed?'Développer le menu':'Réduire le menu'}>{collapsed?<PanelLeftOpen/>:<PanelLeftClose/>}</button><strong>{session.shop.name}</strong></div><div className="topbar-actions"><Install/><button className="icon-button" onClick={toggle} aria-label="Changer de thème">{theme==='light'?<Moon size={20}/>:<Sun size={20}/>}</button><button className="icon-button" disabled={busy} onClick={signOut} aria-label="Se déconnecter"><LogOut size={20}/></button></div></header>
    <main id="accueil">{error&&<p className="form-error" role="alert">{error}</p>}
      {screen==='home'&&<Dashboard onNavigate={navigate} onReceive={()=>{navigate('purchases');setReceiving(true);}} onNotifications={()=>{navigate('stock');setStockNotices(true);}}/>}
      {screen==='products'&&<Products/>}
      {(screen==='stock'||screen==='purchases')&&<Stock key={screen} shop={session.shop} initialView={screen==='purchases'?'purchases':stockNotices?'notices':'history'} initialMovement={received} onReceive={()=>{setReceived(null);setReceiving(true);}} onSection={v=>navigate(v==='purchases'?'purchases':'stock')}/>}
      {(screen==='receivables'||screen==='sales')&&<Receivables key={screen} ownerId={session.user.id} initialView={screen==='sales'?'sales':'clients'} onSection={v=>navigate(v==='sales'?'sales':'receivables')}/>}
      {screen==='documents'&&<Documents initialDoc={issuedDoc} onNew={kind=>{setIssuedDoc(null);setOffer(kind);}}/>}
      {screen==='versements'&&<Versements ownerId={session.user.id}/>}
      {screen==='finance'&&<Finance ownerId={session.user.id}/>}
      {screen==='shop'&&<div className="products-page"><ShopPanel shop={session.shop} onSaved={shop=>setSession(s=>s?{...s,shop}:s)}/><Branding/><Backups/></div>}
      <footer>QuincaPro · BG DIGIT · v1.0</footer></main></div></div>
}
