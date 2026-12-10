import type {Draft} from './types';
import {explain} from './client';
type Change={field:string;before:string;after:string};
export type ImportPreview={rows:Draft[];errors:Record<string,unknown>;valid:boolean;token?:string|null;changes?:{reference:string;name:string;fields:Change[]}[]};
const labels:Record<string,string>={name:'Nom',barcode:'Code-barres',purchase_price:"Prix d'achat",sale_price:'Prix de vente',threshold:'Seuil',category:'Catégorie',description:'Description'};
export function UpdatePreview({preview,busy,onApply}:{preview:ImportPreview;busy:boolean;onApply:()=>void}){
 const changes=preview.changes??[];
 const changed=changes.filter(c=>c.fields.length>0).length;
 return <div className="excel-changes"><h3>{preview.rows.length} produit(s) · {changed} avec modifications</h3><p className="muted">Stock et conditionnements conservés. Avant → Après.</p>
 {Object.entries(preview.errors).map(([i,e])=><p key={i} className="form-error">Produit {i} : {explain(e)}</p>)}
 {changes.map(c=><article key={c.reference} className="excel-change"><strong>{c.name}</strong><small>{c.reference}</small>{c.fields.length===0?<small>Aucun changement.</small>:c.fields.map(f=><div className="excel-field" key={f.field}><strong>{labels[f.field]??f.field}</strong><span className="excel-before">{f.before||'—'}</span><span className="excel-after">{f.after||'—'}</span></div>)}</article>)}
 <button className="primary" disabled={!preview.valid||!preview.token||!changed||busy} onClick={onApply}>Confirmer la mise à jour</button></div>
}
