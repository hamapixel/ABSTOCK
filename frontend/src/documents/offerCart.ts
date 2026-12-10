import {baseQty,integer,lineGross,lineTotal,thousandths,type CartLine} from '../pos/types';
import type {Product} from '../products/types';
export function addOfferProduct(rows:CartLine[],product:Product,key:number){
 const existing=rows.find(r=>r.product.id===product.id&&r.packaging===null&&r.price===product.sale_price&&r.discount==='0'&&/^\d+$/.test(r.quantity));
 if(existing)return rows.map(r=>r.key===existing.key?{...r,quantity:String(BigInt(r.quantity)+1n)}:r);
 if(rows.length>=200)return rows;
 return [...rows,{key,product,packaging:null,quantity:'1',price:product.sale_price,discount:'0'}];
}
export function offerTotals(rows:CartLine[]){
 let subtotal=0n,discount=0n;
 for(const r of rows){baseQty(r);lineTotal(r);subtotal+=lineGross(r);discount+=integer(r.discount);}
 return {subtotal,discount,total:subtotal-discount};
}
export function stepQuantity(value:string,step:1|-1){
 try{const q=thousandths(value)+BigInt(step)*1000n;if(q<=0n)return '1';const whole=q/1000n,fraction=q%1000n;return fraction?String(whole)+'.'+String(fraction).padStart(3,'0').replace(/0+$/,''):String(whole);}catch{return '1';}
}
