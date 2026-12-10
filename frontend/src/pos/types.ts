import type {Product} from '../products/types';
export type CartLine={key:number;product:Product;packaging:number|null;quantity:string;price:string;discount:string};
export type SaleLine={id:number;product_name:string;unit_name:string;package_name:string;quantity:string;base_quantity:string;unit_price:string;gross:string;discount:string;total:string;cost:string};
export type Sale={id:number;reference:string;customer_name:string;customer_phone:string;payment_mode:string;subtotal:string;discount:string;total:string;paid:string;tendered:string;remaining:string;change:string;cost:string;profit:string;actor_name:string;created_at:string;lines:SaleLine[]};
export type Pay='all'|'half'|'other'|'credit';
export function integer(v:string):bigint{if(!/^\d+$/.test(v))throw Error('Montant entier positif requis.');return BigInt(v);}
export function thousandths(v:string):bigint{if(!/^\d+(\.\d{1,3})?$/.test(v))throw Error('Quantité invalide (3 décimales maximum).');const [a,b='']=v.split('.');return BigInt(a)*1000n+BigInt(b.padEnd(3,'0'));}
export function lineGross(r:CartLine){return (thousandths(r.quantity)*integer(r.price)+500n)/1000n;}
export function lineTotal(r:CartLine){const gross=lineGross(r),discount=integer(r.discount);if(discount>gross)throw Error('Remise supérieure au montant.');return gross-discount;}
export function baseQty(r:CartLine){if(!r.product.active)throw Error('Produit archivé : '+r.product.name);const pack=r.product.packagings.find(p=>p.id===r.packaging&&p.active);if(r.packaging!==null&&!pack)throw Error('Conditionnement indisponible : '+r.product.name);const factor=thousandths(pack?.factor??'1');const q=thousandths(r.quantity);if(r.packaging!==null&&q%1000n!==0n)throw Error('Nombre entier de conditionnements requis.');if(q<=0n||q*factor%1000n!==0n)throw Error('Quantité invalide.');return q*factor/1000n;}
export function calculate(rows:CartLine[]){let subtotal=0n,discount=0n;const used=new Map<number,bigint>();for(const r of rows){subtotal+=lineGross(r);discount+=integer(r.discount);lineTotal(r);const qty=(used.get(r.product.id)??0n)+baseQty(r);if(qty>thousandths(r.product.quantity))throw Error('Stock insuffisant : '+r.product.name);used.set(r.product.id,qty);}return {subtotal,discount,total:subtotal-discount};}
export function payment(total:bigint,pay:Pay,custom:string){return pay==='all'?total:pay==='half'?total/2n:pay==='credit'?0n:integer(custom);}
export const formatMoney=(n:bigint|string)=>{try{return BigInt(n).toLocaleString('fr-FR')+' FCFA';}catch{return '—';}};
export function uuid(){const a=crypto.getRandomValues(new Uint8Array(16));a[6]=(a[6]&15)|64;a[8]=(a[8]&63)|128;const s=Array.from(a,v=>v.toString(16).padStart(2,'0')).join('');return [s.slice(0,8),s.slice(8,12),s.slice(12,16),s.slice(16,20),s.slice(20)].join('-');}
