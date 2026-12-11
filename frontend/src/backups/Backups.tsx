import {useEffect,useRef,useState} from 'react';
import {Database,Download,ShieldCheck,RefreshCw,ChevronLeft,ChevronRight,Search} from 'lucide-react';
import Swal from 'sweetalert2';
import {request,errorText} from '../products/client';
import {api,type Session} from '../auth';
import {showSuccess,showProblem} from '../components/feedback';
import type {Paginated} from '../stock/types';
type Backup={name:string;kind:'auto'|'manual'|'safety';size:number;created_at:string;sha256:string};
type Audit={id:number;action:string;target:string;actor:string;created_at:string};
const kinds={auto:'Automatique',manual:'Manuelle',safety:'Sécurité'};
const actions:Record<string,string>={login:'Connexion',logout:'Déconnexion',shop_update:'Paramètres modifiés',backup_create:'Sauvegarde créée',backup_download:'Sauvegarde téléchargée',backup_restore:'Restauration',document_branding_complete:'Identité du document complétée'};
function bytes(size:number){return size>=1048576?(size/1048576).toFixed(1)+' Mo':(size/1024).toFixed(1)+' Ko';}
export default function Backups(){
 const [tab,setTab]=useState<'backup'|'audit'>('backup'),[page,setPage]=useState(1),[q,setQ]=useState(''),[refresh,setRefresh]=useState(0),[data,setData]=useState<Paginated<Backup|Audit>|null>(null),[loading,setLoading]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const lock=useRef(false);
 useEffect(()=>{const c=new AbortController();setLoading(true);setData(null);setError('');const t=window.setTimeout(()=>request<Paginated<Backup|Audit>>((tab==='backup'?'backups/':'security/audit/')+'?'+new URLSearchParams({page:String(page),q}),'GET',undefined,c.signal).then(v=>{if(!c.signal.aborted)setData(v);}).catch(e=>{if(!c.signal.aborted)setError(errorText(e));}).finally(()=>{if(!c.signal.aborted)setLoading(false);}),150);return()=>{clearTimeout(t);c.abort();};},[tab,page,q,refresh]);
 async function operation(item?:Backup){
  if(lock.current)return;lock.current=true;setBusy(true);setError('');
  try{
   const answer=await Swal.fire({title:item?'Télécharger la sauvegarde':'Créer une sauvegarde',text:'Confirmez votre mot de passe.',input:'password',inputAttributes:{autocomplete:'current-password',maxlength:'256'},inputValidator:v=>v?'':'Mot de passe requis.',showCancelButton:true,confirmButtonText:'Confirmer',cancelButtonText:'Retour',heightAuto:false,customClass:{popup:'quinca-dialog'}});
   if(!answer.isConfirmed)return;
   const password=String(answer.value);
   if(item){
    const session=await api<Session>('auth/session/');
    if(!session.user)throw Error('Session expirée.');
    const r=await fetch('/api/v1/backups/'+encodeURIComponent(item.name)+'/download/',{method:'POST',credentials:'same-origin',cache:'no-store',headers:{'Content-Type':'application/json','X-CSRFToken':session.csrf},body:JSON.stringify({password})});
    if(!r.ok){const detail=await r.json().catch(()=>null);throw Error(detail?.error||'Téléchargement impossible.');}
    const blob=await r.blob();if(blob.size<=item.size||!r.headers.get('content-type')?.includes('application/zip'))throw Error('Téléchargement incomplet ou invalide.');
    const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=item.name.replace(/\.dump$/,'.zip');document.body.appendChild(a);a.click();a.remove();window.setTimeout(()=>URL.revokeObjectURL(url),30000);
    showSuccess('Sauvegarde téléchargée');
   }else{
    await request<Backup>('backups/','POST',{password});setPage(1);setRefresh(v=>v+1);showSuccess('Sauvegarde créée');
   }
  }catch(e){setError(errorText(e));showProblem(errorText(e));}finally{lock.current=false;setBusy(false);}
 }
 return <section className="card backup-panel"><div className="section-top"><h2><ShieldCheck size={20}/> Sécurité et sauvegardes</h2><button className="icon-button" aria-label="Actualiser" disabled={loading||busy} onClick={()=>setRefresh(v=>v+1)}><RefreshCw size={18}/></button></div><div className="backup-tabs">{(['backup','audit'] as const).map(v=><button key={v} className={tab===v?'primary':'secondary'} onClick={()=>{setTab(v);setPage(1);setQ('');}}>{v==='backup'?'Sauvegardes':'Historique de sécurité'}</button>)}</div>
 {tab==='backup'?<><div className="backup-header"><div><strong>Sauvegarde quotidienne</strong><small>14 copies automatiques conservées · serveur en marche</small></div><button className="primary" disabled={busy} onClick={()=>operation()}><Database size={18}/> {busy?'Patientez…':'Sauvegarder'}</button></div><p className="muted backup-note">Téléchargez régulièrement une copie sur un support externe protégé. Restauration en maintenance, depuis le terminal.</p></>:<label className="search-field"><Search size={17}/><input aria-label="Rechercher une opération" placeholder="Opération, utilisateur…" value={q} onChange={e=>{setQ(e.target.value);setPage(1);}}/></label>}
 {error&&<p className="form-error" role="alert">{error}</p>}{loading&&<p className="muted">Chargement…</p>}{data?.results.map(x=>{if('name' in x)return <article key={x.name} className="backup-row"><div><strong>{kinds[x.kind]}</strong><small>{new Date(x.created_at).toLocaleString('fr-FR')} · {bytes(x.size)}</small><small>{x.name}</small></div><button className="secondary" disabled={busy} onClick={()=>operation(x)} aria-label={'Télécharger '+x.name}><Download size={17}/> Télécharger</button></article>;return <article className="backup-row" key={x.id}><div><strong>{actions[x.action]??x.action}</strong><small>{x.actor} · {new Date(x.created_at).toLocaleString('fr-FR')}</small><small>{x.target}</small></div></article>;})}{data?.count===0&&<p className="muted">Aucun résultat.</p>}
 <div className="pager"><button className="icon-button" disabled={page<=1||loading} onClick={()=>setPage(v=>v-1)} aria-label="Précédent"><ChevronLeft/></button><span>{page} / {Math.max(1,Math.ceil((data?.count??0)/25))}</span><button className="icon-button" disabled={!data?.next||loading} onClick={()=>setPage(v=>v+1)} aria-label="Suivant"><ChevronRight/></button></div></section>
}
