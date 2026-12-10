import { useState,type FormEvent } from 'react';
import { Save } from 'lucide-react';
import { api,type Shop } from './auth';

function message(e:unknown){return e instanceof Error?e.message:'Opération impossible.'}
export function ShopPanel({shop,onSaved}:{shop:Shop;onSaved:(s:Shop)=>void}){
  const [form,setForm]=useState(shop);const [busy,setBusy]=useState(false);const [feedback,setFeedback]=useState('');const [error,setError]=useState('');
  const fields:[keyof Shop,string,number][]=[['name','Nom de la boutique',120],['phone','Téléphone',40],['address','Adresse',240],['email','Email',254],['nif','NIF',60],['rccm','RCCM',60],['slogan','Slogan',160]];
  async function save(e:FormEvent){e.preventDefault();setBusy(true);setError('');setFeedback('');try{const saved=await api<Shop>('shop/','PATCH',form);setForm(saved);onSaved(saved);setFeedback('Informations enregistrées.');}catch(e){setError(message(e));}finally{setBusy(false);}}
  return <section className="card"><h2>Identité de la boutique</h2><form onSubmit={save} className="form-stack"><div className="fields-grid">{fields.map(([key,label,max])=><label key={key}>{label}<input value={form[key]??''} maxLength={max} required={key==='name'} type={key==='email'?'email':'text'} onChange={e=>setForm({...form,[key]:e.target.value})}/></label>)}</div>{error&&<p className="form-error" role="alert">{error}</p>}{feedback&&<p className="form-success" role="status">{feedback}</p>}<button className="primary" disabled={busy}><Save size={17}/> Enregistrer</button></form></section>
}
