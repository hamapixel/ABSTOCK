import type {Product} from '../products/types';
export type Kind='IN'|'OUT'|'COUNT';
export type Supplier={id:number;name:string;phone:string;address:string;active:boolean;debt?:string};
export type Paginated<T>={count:number;next:string|null;previous:string|null;results:T[]};
export type MovementLine={id:number;product:number;product_name:string;unit_name:string;package_name:string;factor:string;quantity:string;delta:string;before:string;after:string;unit_cost:string;amount:string};
export type Movement={id:number;reference:string;kind:Kind;reason:string;note:string;supplier:number|null;supplier_name:string;total:string;paid:string;remaining:string;payment_mode:string;actor_name:string;created_at:string;lines:MovementLine[]};
export type DraftLine={key:number;product:Product;packaging:number|null;quantity:string;unit_cost:string};
export type Summary={products:number;out:number;low:number;value:string};
export const kinds:Record<Kind,string>={IN:'Approvisionnement',OUT:'Sortie exceptionnelle',COUNT:'Inventaire'};
export const reasons:Record<Kind,Record<string,string>>={IN:{ACHAT:'Achat fournisseur',RETOUR:'Retour hors vente client',AUTRE:'Autre entrée',RETOUR_VENTE:'Retour client (vente)'},OUT:{CASSE:'Casse',PERTE:'Perte',ENDOMMAGE:'Produit endommagé',INTERNE:'Consommation interne',RETOUR_FOURNISSEUR:'Retour fournisseur',AUTRE:'Autre sortie',VENTE:'Vente POS'},COUNT:{INVENTAIRE:'Inventaire physique'}};
// History includes automatic movements: do not label sales as exceptional exits.
export function movementLabel(kind:Kind,reason:string){if(kind==='OUT'&&reason==='VENTE')return 'Vente POS';if(kind==='IN'&&reason==='RETOUR_VENTE')return 'Retour client';if(kind==='IN'&&reason!=='ACHAT')return 'Entrée hors achat';return kinds[kind];}
export function manualReasons(kind:Kind){return Object.entries(reasons[kind]).filter(([key])=>key!=='VENTE'&&key!=='RETOUR_VENTE');}
export function factor(row:DraftLine){return Number(row.product.packagings.find(p=>p.id===row.packaging)?.factor??1);}
export function baseQuantity(row:DraftLine){return Number(row.quantity)*factor(row);}
export function estimate(rows:DraftLine[]){return rows.reduce((n,r)=>n+Math.round(Number(r.quantity)*Number(r.unit_cost)),0);}
export function paidAmount(total:number,mode:'all'|'half'|'other'|'credit',custom:string){return mode==='all'?total:mode==='half'?Math.floor(total/2):mode==='credit'?0:Number(custom);}
export function inputLines(rows:DraftLine[],kind:Kind){return rows.map(r=>({product:r.product.id,packaging:kind==='COUNT'?null:r.packaging,quantity:r.quantity,...(kind==='IN'?{unit_cost:r.unit_cost}:kind==='COUNT'?{expected:r.product.quantity}:{})}));}
