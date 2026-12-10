import { useEffect,useState,type FormEvent } from 'react';
import { Plus, Search, Save, ChevronLeft, ChevronRight, X } from 'lucide-react';
import { api,type Shop,type User,type UserPage } from './auth';

function message(e:unknown){return e instanceof Error?e.message:'Opération impossible.'}
export function ShopPanel({shop,onSaved}:{shop:Shop;onSaved:(s:Shop)=>void}){
  const [form,setForm]=useState(shop);const [busy,setBusy]=useState(false);const [feedback,setFeedback]=useState('');const [error,setError]=useState('');
  const fields:[keyof Shop,string,number][]=[['name','Nom de la boutique',120],['phone','Téléphone',40],['address','Adresse',240],['email','Email',254],['nif','NIF',60],['rccm','RCCM',60],['slogan','Slogan',160]];
  async function save(e:FormEvent){e.preventDefault();setBusy(true);setError('');setFeedback('');try{const saved=await api<Shop>('shop/','PATCH',form);setForm(saved);onSaved(saved);setFeedback('Informations enregistrées.');}catch(e){setError(message(e));}finally{setBusy(false);}}
  return <section className="card"><h2>Identité de la boutique</h2><form onSubmit={save} className="form-stack"><div className="fields-grid">{fields.map(([key,label,max])=><label key={key}>{label}<input value={form[key]??''} maxLength={max} required={key==='name'} type={key==='email'?'email':'text'} onChange={e=>setForm({...form,[key]:e.target.value})}/></label>)}</div>{error&&<p className="form-error" role="alert">{error}</p>}{feedback&&<p className="form-success" role="status">{feedback}</p>}<button className="primary" disabled={busy}><Save size={17}/> Enregistrer</button></form></section>
}
export function UsersPanel(){
  const [page,setPage]=useState(1),[q,setQ]=useState(''),[data,setData]=useState<UserPage|null>(null),[refresh,setRefresh]=useState(0);
  const [edit,setEdit]=useState<User|null>(null),[open,setOpen]=useState(false),[username,setUsername]=useState(''),[phone,setPhone]=useState(''),[password,setPassword]=useState(''),[permissions,setPermissions]=useState<string[]>([]),[active,setActive]=useState(true);
  const [secret,setSecret]=useState(''),[error,setError]=useState(''),[busy,setBusy]=useState(false),[loading,setLoading]=useState(true);
  useEffect(()=>{const controller=new AbortController();setLoading(true);const timer=window.setTimeout(()=>{api<UserPage>('users/?q='+encodeURIComponent(q)+'&page='+page,'GET',undefined,controller.signal).then(v=>{if(!controller.signal.aborted)setData(v);}).catch(e=>{if(!controller.signal.aborted)setError(message(e));}).finally(()=>{if(!controller.signal.aborted)setLoading(false);});},180);return()=>{clearTimeout(timer);controller.abort();};},[q,page,refresh]);
  function show(u:User|null){setEdit(u);setUsername(u?.username??'');setPhone(u?.phone??'');setPassword('');setPermissions(u?.permissions.filter(p=>p in (data?.permissions??{}))??[]);setActive(u?.active??true);setSecret('');setError('');setOpen(true);}
  async function save(e:FormEvent){e.preventDefault();if(busy)return;setBusy(true);setError('');try{
    if(edit){await api<User>('users/'+edit.id+'/','PATCH',{phone,permissions,active,...(password?{password}:{})});setOpen(false);}
    else{const r=await api<{enrollment_key:string}>('users/','POST',{username,phone,password,permissions});setSecret(r.enrollment_key);}
    setPassword('');setRefresh(v=>v+1);
  }catch(e){setError(message(e));}finally{setBusy(false);}}
  return <section className="card"><div className="section-top"><div><h2>Utilisateurs</h2><p className="muted">{data?.count??0} compte(s)</p></div><button className="primary" onClick={()=>show(null)} disabled={!data || open}><Plus size={18}/> Vendeur</button></div>
    <label className="search-field"><Search size={18}/><input aria-label="Rechercher un utilisateur" placeholder="Rechercher…" value={q} onChange={e=>{setQ(e.target.value);setPage(1);}}/></label>
    {loading&&<p className="muted" role="status">Chargement…</p>}
    <div className="user-list">{data?.results.map(u=><article className="user-row" key={u.id}><div><strong>{u.username}</strong><small>{u.phone??'Sans téléphone'}</small></div><span className={u.active?'pill active':'pill'}>{u.role==='OWNER'?'Administrateur':u.active?'Vendeur':'Désactivé'}</span>{u.role==='SELLER'&&<button className="secondary" disabled={open} onClick={()=>show(u)}>Modifier</button>}</article>)}</div>
    {!loading && data?.results.length===0&&<p className="muted">Aucun résultat.</p>}
    <div className="pager"><button className="icon-button" aria-label="Page précédente" disabled={page===1||loading} onClick={()=>setPage(p=>p-1)}><ChevronLeft/></button><span>{data?.page??1} / {data?.pages??1}</span><button className="icon-button" aria-label="Page suivante" disabled={loading||page>=(data?.pages??1)} onClick={()=>setPage(p=>p+1)}><ChevronRight/></button></div>
    {open&&<div className="edit-panel"><div className="section-top"><h2>{edit?'Modifier le vendeur':'Nouveau vendeur'}</h2><button className="icon-button" aria-label="Fermer" disabled={busy} onClick={()=>{setOpen(false);setSecret('');setPassword('');}}><X/></button></div>
      {secret?<div className="enrollment"><strong>Clé de configuration à remettre au vendeur en privé</strong><p>Ajouter un compte temporel (TOTP) dans son application d'authentification. Cette clé ne sera plus affichée.</p><code>{secret}</code><button className="primary" onClick={()=>{setSecret('');setOpen(false);}}>Terminer</button></div>:<form className="form-stack" onSubmit={save}>
        <div className="fields-grid"><label>Identifiant<input required disabled={!!edit} minLength={3} maxLength={50} value={username} onChange={e=>setUsername(e.target.value)}/></label><label>Téléphone (facultatif)<input type="tel" value={phone} onChange={e=>setPhone(e.target.value)}/></label><label>{edit?'Nouveau mot de passe (facultatif)':'Mot de passe'}<input type="password" autoComplete="new-password" minLength={8} maxLength={256} required={!edit} value={password} onChange={e=>setPassword(e.target.value)}/></label></div>
        <strong>Autorisations supplémentaires</strong><div className="fields-grid">{Object.entries(data?.permissions??{}).map(([key,label])=><label className="check-label" key={key}><input type="checkbox" checked={permissions.includes(key)} onChange={e=>setPermissions(old=>e.target.checked?[...old,key]:old.filter(v=>v!==key))}/>{label}</label>)}</div>
        {edit&&<label className="check-label"><input type="checkbox" checked={active} onChange={e=>setActive(e.target.checked)}/> Compte actif</label>}
        <button className="primary" disabled={busy}><Save size={17}/> {busy?'Enregistrement…':'Enregistrer'}</button>
      </form>}</div>}
    {error&&<p className="form-error" role="alert">{error}</p>}
  </section>
}
