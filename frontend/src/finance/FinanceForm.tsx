import {showSuccess} from '../components/feedback';
import {useRef,useState,type FormEvent} from 'react';
import {Save,RefreshCw} from 'lucide-react';
import Swal from 'sweetalert2';
import {request,errorText,ProductError} from '../products/client';
import {formatMoney,uuid} from '../pos/types';
import {categories,modes,paymentAmount,validAmount,pendingKey,type Debt,type Entry,type Mode,type Payload} from './types';
export type Action={kind:'EXPENSE'}|{kind:'SUPPLIER';debt:Debt}|{kind:'REVERSAL';entry:Entry};
export default function FinanceForm({ownerId,action,pending:initial,onDone,onBack}:{ownerId:number;action:Action;pending:Payload|null;onDone:()=>void;onBack:()=>void}){
 const [pending,setPending]=useState(initial),[choice,setChoice]=useState<'all'|'half'|'other'>('all'),[amount,setAmount]=useState(''),[category,setCategory]=useState<keyof typeof categories>('AUTRE'),[mode,setMode]=useState<Mode>('ESPECES'),[note,setNote]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const lock=useRef(false),key=pendingKey(ownerId);
 const value=action.kind==='SUPPLIER'?paymentAmount(action.debt.remaining,choice,amount):action.kind==='REVERSAL'?action.entry.amount:amount;
 async function transmit(payload:Payload){
  const controller=new AbortController(),timer=window.setTimeout(()=>controller.abort(),30000);
  try{const result=await request<Entry>('finance/entries/','POST',payload,controller.signal);if(!result?.id)throw Error('Réponse incomplète.');localStorage.removeItem(key);setPending(null);onDone();showSuccess(payload.kind==='SUPPLIER'?'Règlement enregistré':payload.kind==='REVERSAL'?'Dépense annulée':'Dépense enregistrée',formatMoney(result.amount));}
  catch(e){if(e instanceof ProductError&&e.status===400&&(e.details as {rejected?:boolean})?.rejected){try{localStorage.removeItem(key);setPending(null);setError(errorText(e));}catch{setError('Rejet confirmé, mais stockage local indisponible.');}}else setError('Résultat non confirmé. Ne répétez pas le règlement physique. Reprenez la même opération. '+errorText(e));}
  finally{clearTimeout(timer);}
 }
 async function retry(){if(lock.current||!pending)return;lock.current=true;setBusy(true);setError('');try{await transmit(pending);}finally{lock.current=false;setBusy(false);}}
 async function submit(e:FormEvent){e.preventDefault();if(lock.current||pending||!note.trim()||!validAmount(value,action.kind==='SUPPLIER'?action.debt.remaining:undefined))return;lock.current=true;setBusy(true);setError('');try{
  const payload:Payload={request_id:uuid(),kind:action.kind,note,amount:value,payment_mode:mode,...(action.kind==='EXPENSE'?{category}:action.kind==='SUPPLIER'?{purchase:action.debt.id,expected:action.debt.remaining}:{original:action.entry.id})};
  const answer=await Swal.fire({title:action.kind==='REVERSAL'?'Confirmer la restitution de la dépense ?':'Confirmer le décaissement ?',text:formatMoney(value)+' · '+note,icon:'warning',showCancelButton:true,confirmButtonText:'Confirmer',cancelButtonText:'Annuler',focusCancel:true,heightAuto:false,customClass:{popup:'quinca-dialog'}});
  if(!answer.isConfirmed)return;
  if(localStorage.getItem(key))throw Error('Une opération non confirmée existe. Retournez à Finances et reprenez-la.');
  localStorage.setItem(key,JSON.stringify(payload));setPending(payload);await transmit(payload);
 }catch(e){setError(errorText(e));}finally{lock.current=false;setBusy(false);}}
 return <section className="card finance-form"><div className="section-top"><h2>{pending?'Opération à reprendre':action.kind==='EXPENSE'?'Nouvelle dépense':action.kind==='SUPPLIER'?'Régler un fournisseur':'Annuler une dépense'}</h2><button className="secondary" disabled={busy||!!pending} onClick={onBack}>Retour</button></div>{error&&<p className="form-error" role="alert">{error}</p>}{pending?<><p>Résultat non confirmé. Vérifiez le règlement physique et reprenez uniquement cette opération.</p><button className="primary" disabled={busy} onClick={retry}><RefreshCw size={18}/> Reprendre</button></>:<form className="form-stack" onSubmit={submit}><fieldset className="stock-fieldset" disabled={busy}>
 {action.kind==='SUPPLIER'&&<><div className="finance-callout"><strong>{action.debt.supplier_name}</strong><small>{action.debt.reference}</small><span>Reste à payer : <strong>{formatMoney(action.debt.remaining)}</strong></span></div><div className="stock-pay">{([['all','Tout'],['half','Moitié'],['other','Autre']] as const).map(([k,l])=><button type="button" key={k} className={choice===k?'primary':'secondary'} onClick={()=>setChoice(k)}>{l}</button>)}</div></>}
 {action.kind==='EXPENSE'&&<label>Catégorie<select value={category} onChange={e=>setCategory(e.target.value as keyof typeof categories)}>{Object.entries(categories).map(([k,l])=><option key={k} value={k}>{l}</option>)}</select></label>}
 {(action.kind==='EXPENSE'||action.kind==='SUPPLIER'&&choice==='other')&&<label>Montant FCFA<input required inputMode="numeric" pattern="[0-9]+" maxLength={24} value={amount} onChange={e=>setAmount(e.target.value)}/></label>}
 {action.kind==='REVERSAL'?<p>À utiliser uniquement si la somme de la dépense a réellement été récupérée ou si la saisie d’origine était erronée. Une écriture inverse sera conservée.</p>:<label>Mode de paiement<select value={mode} onChange={e=>setMode(e.target.value as Mode)}>{Object.entries(modes).map(([k,l])=><option key={k} value={k}>{l}</option>)}</select></label>}
 <label>Motif / observation<input required maxLength={500} value={note} onChange={e=>setNote(e.target.value)}/></label>
 <div className="stock-total"><span>Montant</span><strong>{validAmount(value)?formatMoney(value):'—'}</strong></div>{action.kind==='SUPPLIER'&&validAmount(value,action.debt.remaining)&&<div className="stock-total"><span>Reste après règlement</span><strong>{formatMoney(String(BigInt(action.debt.remaining)-BigInt(value)))}</strong></div>}
 <button className="primary" disabled={busy||!note.trim()||!validAmount(value,action.kind==='SUPPLIER'?action.debt.remaining:undefined)}><Save size={18}/> {busy?'Enregistrement…':'Confirmer'}</button></fieldset></form>}</section>
}
