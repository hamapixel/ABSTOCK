import type {Sale,SaleLine} from '../pos/types';
export type Kind='PAYMENT'|'RETURN'|'CANCEL'|'REFUND';
export const labels:Record<Kind,string>={PAYMENT:'Encaissement',RETURN:'Retour partiel',CANCEL:'Annulation',REFUND:'Remboursement sans retour'};
export type Client={client_key:string;name:string;phone:string;debt:string;count:number};
export type SaleRow={id:number;reference:string;customer_name:string;customer_phone:string;created_at:string;total:string;paid:string;remaining:string};
export type Current={total:string;paid:string;remaining:string;collected:string;credit:string;refunded:string;cost:string;profit:string;cancelled:boolean;version:number};
export type ReturnRow={line:number;product:number;name:string;unit:string;quantity:string;base_quantity:string;credit:string;cost:string;restock:boolean};
export type Operation={id:number;reference:string;kind:Kind;collected:string;credit:string;refunded:string;reason:string;payment_mode:string;rows:ReturnRow[];created_at:string;actor_name:string};
export type Detail=Omit<Sale,'lines'>&{current:Current;lines:(SaleLine&{returned:string})[];operations:Operation[]};
export type Payload={request_id:string;version:number;kind:Kind;amount:string;payment_mode:string;reason:string;lines:{line:number;quantity:string;restock:boolean}[];restock:boolean};
export type Plan={collected:string;credit:string;refunded:string;remaining_after:string;cost_reversed:string;rows:ReturnRow[]};
export function paymentAmount(remaining:string,choice:'all'|'half'|'other',custom:string){return choice==='all'?remaining:choice==='half'?String(BigInt(remaining)/2n):custom;}
export function pendingKey(owner:number,sale:number){return 'quincapro.receivables.v1.'+owner+'.'+sale;}
