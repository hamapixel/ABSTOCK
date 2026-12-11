import {showSuccess} from '../components/feedback';
import { useState,type FormEvent } from 'react';
import { Plus, Trash2, Copy, Save, ChevronDown, PackagePlus } from 'lucide-react';
import { blank,blankPackage,duplicate,editPayload,type Draft,type Unit,type Product } from './types';
import { request,ProductError,errorText,explain } from './client';
type Props={units:Unit[];mode:'single'|'batch'|'edit';initial?:Draft[];product?:Product;onDone:()=>void;onCancel:()=>void};
export default function ProductForm({units,mode,initial,product,onDone,onCancel}:Props){
 const multi=mode!=='edit';
 const [rows,setRows]=useState<Draft[]>(initial??[blank(units.find(u=>u.name==='PCS')?.id??units[0]?.id??null)]);
 const [expanded,setExpanded]=useState<number[]>([]);
 const [busy,setBusy]=useState(false),[error,setError]=useState(''),[rowErrors,setRowErrors]=useState<Record<string,unknown>>({});
 function change(i:number,patch:Partial<Draft>){setRows(old=>old.map((r,n)=>n===i?{...r,...patch}:r));}
 function add(){setRows(old=>[...old,blank(units.find(u=>u.name==='PCS')?.id??null)]);}
 async function save(e:FormEvent){e.preventDefault();if(busy)return;setBusy(true);setError('');setRowErrors({});
 try{if(mode==='edit'&&product)await request('products/'+product.id+'/','PATCH',editPayload(rows[0]));
 else if(mode==='single'&&rows.length===1)await request('products/','POST',rows[0]);
 else await request('products/batch/','POST',{rows});
 onDone();showSuccess('Produit(s) enregistré(s)');}catch(e){setError(errorText(e));if(e instanceof ProductError && multi&&e.details&&typeof e.details==='object')setRowErrors(e.details as Record<string,unknown>);}finally{setBusy(false);}}
 return <form className="form-stack product-form" onSubmit={save}>
 <div className="section-top product-form-heading"><div><h2><PackagePlus size={20}/> {mode==='edit'?'Modifier le produit':rows.length>1?'Ajouter plusieurs produits':'Nouveau produit'}</h2>{multi&&<small className="muted">{rows.length} produit(s) à enregistrer</small>}</div><button type="button" className="secondary" disabled={busy} onClick={onCancel}>Retour</button></div>
 {rows.map((row,i)=><section key={i} className="product-entry">
 <div className="section-top product-entry-heading"><strong><span className="product-index">{i+1}</span> {row.name.trim()||'Nouveau produit'}</strong>{multi&&<div className="product-actions"><button type="button" className="icon-button" aria-label="Dupliquer la ligne" disabled={rows.length>=500||busy} onClick={()=>setRows(old=>[...old,duplicate(row)])}><Copy size={17}/></button><button type="button" className="icon-button danger" aria-label="Supprimer la ligne" disabled={rows.length===1||busy} onClick={()=>{setRows(old=>old.filter((_,n)=>n!==i));setExpanded([]);setRowErrors({});}}><Trash2 size={17}/></button></div>}</div>
 <div className="product-fields">
 <label className="wide">Nom du produit<input required maxLength={180} value={row.name} onChange={e=>change(i,{name:e.target.value})}/></label>
 <label>Unité<select required disabled={mode==='edit'} value={row.unit??''} onChange={e=>change(i,{unit:Number(e.target.value)||null})}><option value="">Choisir</option>{units.map(u=><option key={u.id} value={u.id}>{u.name}</option>)}</select></label>
 <label>Prix d'achat (FCFA)<input required inputMode="numeric" pattern="[0-9]+" value={row.purchase_price} onChange={e=>change(i,{purchase_price:e.target.value})}/></label>
 <label>Prix de vente (FCFA)<input required inputMode="numeric" pattern="[0-9]+" value={row.sale_price} onChange={e=>change(i,{sale_price:e.target.value})}/></label>
 <label>{mode==='edit'?'Stock actuel':'Stock initial'}<input required disabled={mode==='edit'} inputMode="decimal" value={row.quantity} onChange={e=>change(i,{quantity:e.target.value.replace(',','.')})}/></label>
 <label>Seuil d'alerte<input required inputMode="decimal" value={row.threshold} onChange={e=>change(i,{threshold:e.target.value.replace(',','.')})}/></label>
 </div>
 <button type="button" className="link-button product-more" aria-expanded={expanded.includes(i)||row.packagings.length>0} onClick={()=>setExpanded(old=>old.includes(i)?old.filter(x=>x!==i):[...old,i])}><ChevronDown size={16}/> Référence, catégorie et conditionnements ({row.packagings.length})</button>
 {(expanded.includes(i)||row.packagings.length>0)&&<div className="product-extra">
 <div className="fields-grid"><label>Référence (automatique si vide)<input value={row.reference} maxLength={64} onChange={e=>change(i,{reference:e.target.value})}/></label><label>Code-barres<input value={row.barcode} maxLength={80} onChange={e=>change(i,{barcode:e.target.value})}/></label><label>Catégorie<input value={row.category} maxLength={100} onChange={e=>change(i,{category:e.target.value})}/></label><label>Description<input value={row.description} onChange={e=>change(i,{description:e.target.value})}/></label></div>
 {row.packagings.map((p,j)=><div key={j} className="package-row">
 <label>Conditionnement<input required maxLength={60} value={p.name} onChange={e=>change(i,{packagings:row.packagings.map((v,n)=>n===j?{...v,name:e.target.value}:v)})}/></label>
 <label>Unités par lot<input required disabled={!!p.id} inputMode="decimal" value={p.factor} onChange={e=>change(i,{packagings:row.packagings.map((v,n)=>n===j?{...v,factor:e.target.value.replace(',','.')}:v)})}/></label>
 <label>Prix achat<input required inputMode="numeric" pattern="[0-9]+" value={p.purchase_price} onChange={e=>change(i,{packagings:row.packagings.map((v,n)=>n===j?{...v,purchase_price:e.target.value}:v)})}/></label>
 <label>Prix vente<input required inputMode="numeric" pattern="[0-9]+" value={p.sale_price} onChange={e=>change(i,{packagings:row.packagings.map((v,n)=>n===j?{...v,sale_price:e.target.value}:v)})}/></label>
 {p.id?<label className="check-label"><input type="checkbox" checked={p.active} onChange={e=>change(i,{packagings:row.packagings.map((v,n)=>n===j?{...v,active:e.target.checked}:v)})}/> Actif</label>:<button type="button" className="icon-button danger" aria-label="Supprimer le conditionnement" onClick={()=>change(i,{packagings:row.packagings.filter((_,n)=>n!==j)})}><Trash2 size={17}/></button>}
 </div>)}
 <button type="button" className="secondary" disabled={row.packagings.length>=50} onClick={()=>change(i,{packagings:[...row.packagings,blankPackage()]})}><Plus size={16}/> Conditionnement</button></div>}
 {rowErrors[String(i+1)]!=null&&<p className="form-error">{explain(rowErrors[String(i+1)])}</p>}
 </section>)}
 {error&&<p className="form-error" role="alert">{error}</p>}
 <div className="product-form-footer">{multi&&<button type="button" className="secondary add-line" disabled={busy||rows.length>=500} onClick={add}><Plus size={18}/> Ajouter un produit</button>}<button className="primary" disabled={busy}><Save size={18}/>{busy?'Enregistrement…':multi?'Enregistrer '+rows.length+' produit(s)':'Enregistrer'}</button></div>
 </form>
}
