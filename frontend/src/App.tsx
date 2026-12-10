import { useEffect, useState } from 'react';
import { Box, Database, House, Layers3, Moon, Sun, ShieldCheck, RefreshCw, PanelLeftClose, PanelLeftOpen } from 'lucide-react';
import { resolveTheme, type Theme } from './theme';
import { checkHealth } from './health';

const phases = ['Fondation', 'Authentification', 'Produits', 'Stock', 'Point de vente', 'Documents', 'Recouvrement', 'Finances', 'Pilotage', 'Qualité', 'Commercialisation'];
function initialTheme(): Theme {
  let saved: string | null = null;
  try { saved = localStorage.getItem('quincapro-theme'); } catch { /* storage may be blocked */ }
  return resolveTheme(saved, window.matchMedia('(prefers-color-scheme: dark)').matches);
}
export default function App() {
  const [theme, setTheme] = useState<Theme>(initialTheme);
  const [status, setStatus] = useState<'checking' | 'ready' | 'error'>('checking');
  const [attempt, setAttempt] = useState(0);
  const [collapsed, setCollapsed] = useState(false);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem('quincapro-theme', theme); } catch { /* optional preference */ }
  }, [theme]);
  useEffect(() => {
    const controller = new AbortController();
    setStatus('checking');
    const timer = window.setTimeout(() => { setStatus('error'); controller.abort(); }, 8000);
    checkHealth(controller.signal).then(ok => { if (!controller.signal.aborted) setStatus(ok ? 'ready' : 'error'); })
      .catch(() => { if (!controller.signal.aborted) setStatus('error'); })
      .finally(() => window.clearTimeout(timer));
    return () => { controller.abort(); window.clearTimeout(timer); };
  }, [attempt]);
  return <div className={collapsed ? 'layout collapsed' : 'layout'}>
    <aside className="sidebar">
      <a className="brand" href="#accueil"><span className="brand-icon"><Box size={24}/></span><span className="brand-label">QuincaPro<small>BG DIGIT</small></span></a>
      <nav aria-label="Navigation principale"><a href="#accueil"><House size={20}/><span>Accueil</span></a><a href="#phases"><Layers3 size={20}/><span>Phases</span></a></nav>
    </aside>
    <div className="workspace">
      <header className="topbar"><div className="topbar-title"><button className="icon-button desktop-only" aria-label={collapsed ? 'Développer le menu' : 'Réduire le menu'} onClick={() => setCollapsed(!collapsed)}>{collapsed ? <PanelLeftOpen size={20}/> : <PanelLeftClose size={20}/>}</button><strong>QuincaPro</strong></div><button className="icon-button" aria-label={theme === 'light' ? 'Activer le thème sombre' : 'Activer le thème clair'} onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')}>{theme === 'light' ? <Moon size={20}/> : <Sun size={20}/>}</button></header>
      <main id="accueil">
        <section className="hero"><span className="eyebrow">P01 · FONDATION</span><h1>Votre espace commercial</h1><p>Achetez. Vendez. Gérez. En toute simplicité.</p></section>
        <section className="cards" aria-label="État de la fondation">
          <article className="card"><span className="tile-icon blue"><Database/></span><h2>Connexion serveur</h2><p role="status" className={'status ' + status}>{status === 'ready' ? 'API et base accessibles' : status === 'checking' ? 'Vérification…' : 'Serveur indisponible'}</p><button className="secondary" onClick={() => setAttempt(a => a + 1)} disabled={status === 'checking'}><RefreshCw size={16}/> Réessayer</button></article>
          <article className="card"><span className="tile-icon green"><ShieldCheck/></span><h2>Installation indépendante</h2><p>Une boutique, un stock, une base de données.</p><small>Authentification et permissions : P02.</small></article>
        </section>
        <section id="phases" className="roadmap"><h2>Plan de développement</h2><div className="phase-grid">{phases.map((name, i) => <article key={name} className="phase"><span>P{String(i + 1).padStart(2, '0')}</span><strong>{name}</strong><small>{i === 0 ? 'En validation' : 'À venir'}</small></article>)}</div></section>
        <footer>QuincaPro · BG DIGIT — environnement de développement</footer>
      </main>
    </div>
  </div>;
}
