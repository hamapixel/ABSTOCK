import type {CartLine,Pay} from './types';
export type SalePayload={request_id:string;customer_name:string;customer_phone:string;payment_mode:string;paid:string;tendered:string;lines:{product:number;packaging:number|null;quantity:string;unit_price:string;discount:string}[]};
export type Draft={rows:CartLine[];name:string;phone:string;pay:Pay;custom:string;mode:string;cash:string;pending:SalePayload|null};
export type StorageLike=Pick<Storage,'getItem'|'setItem'|'removeItem'>;
export const emptyDraft=():Draft=>({rows:[],name:'',phone:'',pay:'all',custom:'',mode:'ESPECES',cash:'',pending:null});
export const draftKey=(owner:number)=>'quincapro.pos.v1.'+owner;
const uuidPattern=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export function loadDraft(storage:StorageLike,key:string):Draft{
 const raw=storage.getItem(key);if(raw===null)return emptyDraft();
 const d=JSON.parse(raw) as Draft;
 if(!d||!Array.isArray(d.rows)||d.rows.length>200||d.rows.some(r=>!r||!Number.isSafeInteger(r.key)||!r.product||!Number.isSafeInteger(r.product.id)||!Array.isArray(r.product.packagings)||typeof r.quantity!=='string'||typeof r.price!=='string'||typeof r.discount!=='string')||!['all','half','other','credit'].includes(d.pay)||![d.name,d.phone,d.custom,d.mode,d.cash].every(v=>typeof v==='string')||!(d.pending===null||d.pending&&uuidPattern.test(d.pending.request_id)&&Array.isArray(d.pending.lines)&&d.pending.lines.length>0))throw Error('Panier local illisible. Vérifiez l’historique avant toute nouvelle vente.');
 return d;
}
export function saveDraft(storage:StorageLike,key:string,draft:Draft){storage.setItem(key,JSON.stringify(draft));}
export function isDefinitiveRejection(error:unknown):boolean{
 if(!error||typeof error!=='object')return false;
 const e=error as {status?:number;details?:{rejected?:boolean}};
 return e.status===400&&e.details?.rejected===true;
}
