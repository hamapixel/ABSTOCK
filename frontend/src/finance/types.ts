export const categories={LOYER:'Loyer',SALAIRES:'Salaires',TRANSPORT:'Transport',ELECTRICITE:'Électricité',EAU:'Eau',INTERNET:'Internet',ENTRETIEN:'Entretien',IMPOTS:'Impôts et taxes',AUTRE:'Autre'};
export const kinds={SALE:'Vente comptant / paiement initial',COLLECTION:'Recouvrement client',REFUND:'Remboursement client',PURCHASE:'Paiement initial achat',EXPENSE:'Dépense',SUPPLIER:'Règlement fournisseur',REVERSAL:'Annulation de dépense',DEPOSIT:'Versement rapide',DEPOSIT_CANCEL:'Annulation de versement'};
export const modes={ESPECES:'Espèces',MOBILE:'Mobile Money',VIREMENT:'Virement',CHEQUE:'Chèque'};
export type Mode=keyof typeof modes;
export type Entry={id:number;reference:string;kind:'EXPENSE'|'SUPPLIER'|'REVERSAL';amount:string;payment_mode:Mode;category:keyof typeof categories|'';note:string;purchase:number|null;purchase_reference:string;supplier_name:string;original:number|null;reversed:boolean;created_at:string;actor_name:string};
export type Debt={id:number;reference:string;supplier_name:string;created_at:string;total:string;paid:string;remaining:string};
export type Event={created_at:string;event_id:number;event_kind:keyof typeof kinds;event_ref:string;event_mode:Mode;event_desc:string;event_amount:string;event_direction:'IN'|'OUT'};
export type Summary=Record<'deposits'|'deposit_cancellations'|'sales'|'sales_initial'|'credits'|'cost'|'gross_profit'|'expenses'|'expense_paid'|'expense_reversed'|'net_profit'|'sale_paid'|'debt_collected'|'refunds'|'purchases'|'purchase_paid'|'supplier_paid'|'incoming'|'outgoing'|'cash_flow'|'customer_debt'|'supplier_debt',string>&{start:string|null;end:string|null};
export type Payload={request_id:string;kind:Entry['kind'];amount?:string;expected?:string;purchase?:number;original?:number;payment_mode?:Mode;category?:keyof typeof categories;note:string};
export function paymentAmount(remaining:string,choice:'all'|'half'|'other',custom:string){return choice==='all'?remaining:choice==='half'?String(BigInt(remaining)/2n):custom;}
export function validAmount(amount:string,max?:string){return /^\d{1,24}$/.test(amount)&&BigInt(amount)>0n&&(max===undefined||BigInt(amount)<=BigInt(max));}
export function pendingKey(owner:number){return 'quincapro.finance.pending.v1.'+owner;}
