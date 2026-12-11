import {showSuccess} from '../components/feedback';
import {useState,useRef,type FormEvent} from 'react';
import {CheckCircle,RefreshCw} from 'lucide-react';
import Swal from 'sweetalert2';
import {request,errorText,ProductError} from '../products/client';
import {formatMoney,uuid,thousandths} from '../pos/types';
import {labels,paymentAmount,pendingKey,type Detail,type Kind,type Payload,type Plan,type Operation} from './types';

function restore(key:string):{payload:Payload|null;error:string}{try{const raw=sessionStorage.getItem(key);if(!raw)return {payload:null,error:''};const p=JSON.parse(raw) as Payload;if(!p||!p.request_id||!Array.isArray(p.lines)||!p.kind)throw Error();return {payload:p,error:''};}catch{return {payload:null,error:'Sauvegarde de reprise indisponible. Vérifiez les opérations avant de continuer.'};}}
const modes=[['ESPECES','Espèces'],['MOBILE','Mobile Money'],['VIREMENT','Virement'],['CHEQUE','Chèque']];
function available(q:string,ret:string){const v=thousandths(q)-thousandths(ret);return String(v/1000n)+(v%1000n?'.'+String(v%1000n).padStart(3,'0').replace(/0+$/,''):'');}
export default function AdjustmentForm({sale,kind,ownerId,onDone,onBack}:{sale:Detail;kind:Kind;ownerId:number;onDone:()=>void;onBack:()=>void}){
 const key=pendingKey(ownerId,sale.id);
 const [initial]=useState(()=>restore(key)),[pending,setPending]=useState<Payload|null>(initial.payload),[busy,setBusy]=useState(false),[error,setError]=useState(initial.error),[choice,setChoice]=useState<'all'|'half'|'other'>('all'),[amount,setAmount]=useState(''),[mode,setMode]=useState('ESPECES'),[reason,setReason]=useState(''),[restock,setRestock]=useState(true),[lines,setLines]=useState<Record<number,{quantity:string;restock:boolean}>>({});
 const lock=useRef(false);
 const isPayment=kind==='PAYMENT',isRefund=kind==='REFUND';
 const value=isPayment?paymentAmount(sale.current.remaining,choice,amount):isRefund?amount:'0';
 async function transmit(payload:Payload){
  if(lock.current)return;lock.current=true;setBusy(true);setError('');
  const c=new AbortController();const timer=window.setTimeout(()=>c.abort(),30000);
  try{const result=await request<Operation>('receivables/sales/'+sale.id+'/adjust/','POST',payload,c.signal);if(!result?.id)throw Error('Réponse incomplète.');sessionStorage.removeItem(key);setPending(null);onDone();showSuccess('Opération enregistrée',labels[payload.kind]);}
  catch(e){if(e instanceof ProductError&&e.status===400&&(e.details as {rejected?:boolean})?.rejected===true){try{sessionStorage.removeItem(key);setPending(null);setError(errorText(e));}catch{setError('Rejet confirmé, mais sauvegarde locale indisponible.');}}else setError('Résultat non confirmé. Ne répétez pas le paiement physique. Reprenez la même opération : '+errorText(e));}finally{window.clearTimeout(timer);lock.current=false;setBusy(false);}
 }
 async function submit(e:FormEvent){e.preventDefault();if(busy||pending||initial.error||!reason.trim())return;setBusy(true);setError('');
  try{const payload:Payload={request_id:uuid(),version:sale.current.version,kind,amount:value||'0',payment_mode:mode,reason,lines:kind==='RETURN'?Object.entries(lines).filter(([,v])=>v.quantity.trim()&&v.quantity!=='0').map(([id,v])=>({line:Number(id),...v})):[],restock};
   const preview=await request<Plan>('receivables/sales/'+sale.id+'/preview/','POST',payload);
   payload.payment_mode=BigInt(preview.collected)>0n||BigInt(preview.refunded)>0n?mode:'';
   const answer=await Swal.fire({title:'Confirmer '+labels[kind].toLowerCase()+' ?',text:'Encaissement : '+formatMoney(preview.collected)+' · Remboursement : '+formatMoney(preview.refunded)+' · Dette après : '+formatMoney(preview.remaining_after),icon:'warning',showCancelButton:true,confirmButtonText:'Valider',cancelButtonText:'Annuler',focusCancel:true,heightAuto:false,customClass:{popup:'quinca-dialog'}});
   if(!answer.isConfirmed)return;
   sessionStorage.setItem(key,JSON.stringify(payload));setPending(payload);await transmit(payload);
  }catch(e){setError(errorText(e));}finally{setBusy(false);}
 }
 return <section className="card"><div className="section-top"><h2>{pending?'Opération à reprendre':labels[kind]}</h2><button className="secondary" disabled={busy||!!pending} onClick={onBack}>Retour</button></div>{error&&<p className="form-error" role="alert">{error}</p>}
 {pending?<><p>Le résultat du serveur n'est pas confirmé. Ne demandez ni nouveau paiement ni nouveau remboursement au client.</p><button className="primary" disabled={busy} onClick={()=>transmit(pending)}><RefreshCw size={17}/> Reprendre la même opération</button></>:<form className="form-stack" onSubmit={submit}><fieldset disabled={busy} className="stock-fieldset">
 {isPayment&&<><p>Dette actuelle : <strong>{formatMoney(sale.current.remaining)}</strong></p><div className="stock-pay">{([['all','Tout'],['half','Moitié'],['other','Autre']] as const).map(([k,l])=><button type="button" key={k} className={choice===k?'primary':'secondary'} onClick={()=>setChoice(k)}>{l}</button>)}</div>{choice==='other'&&<label>Montant encaissé<input required inputMode="numeric" pattern="[0-9]+" value={amount} onChange={e=>setAmount(e.target.value)}/></label>}<div className="stock-total"><span>À encaisser</span><strong>{formatMoney(value)}</strong></div></>}
 {isRefund&&<><p className="muted">Remboursement commercial sans retour de marchandises. Maximum encaissé net : {formatMoney(sale.current.paid)}.</p><label>Montant à rembourser<input required inputMode="numeric" pattern="[0-9]+" value={amount} onChange={e=>setAmount(e.target.value)}/></label></>}
 {kind==='RETURN'&&<><p className="muted">Quantités dans l’unité ou le conditionnement de la vente d’origine.</p>{sale.lines.map(l=>{const max=available(l.quantity,l.returned);return <article className="stock-line" key={l.id}><strong>{l.product_name}</strong><small>Restant à retourner : {max} {l.package_name||l.unit_name}</small><label>Quantité retournée<input disabled={max==='0'} inputMode="decimal" value={lines[l.id]?.quantity??''} placeholder="0" onChange={e=>setLines(v=>({...v,[l.id]:{quantity:e.target.value.replace(',','.'),restock:v[l.id]?.restock??true}}))}/></label><label className="check-label"><input type="checkbox" checked={lines[l.id]?.restock??true} onChange={e=>setLines(v=>({...v,[l.id]:{quantity:v[l.id]?.quantity??'',restock:e.target.checked}}))}/> Remettre en stock</label></article>;})}</>}
 {kind==='CANCEL'&&<><p className="muted">La totalité du solde sera annulée. Les quantités non encore retournées seront régularisées.</p><label className="check-label"><input type="checkbox" checked={restock} onChange={e=>setRestock(e.target.checked)}/> Toutes les marchandises restantes sont récupérées et remises en stock</label></>}
 <label>Mode de règlement (si mouvement d’argent)<select value={mode} onChange={e=>setMode(e.target.value)}>{modes.map(([k,l])=><option key={k} value={k}>{l}</option>)}</select></label><label>Motif<input required maxLength={500} value={reason} onChange={e=>setReason(e.target.value)} placeholder={isPayment?'Règlement client':'Motif de la régularisation'}/></label><button className="primary" disabled={busy||!!initial.error}><CheckCircle size={18}/> Vérifier et confirmer</button></fieldset></form>}</section>
}
