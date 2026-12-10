import {describe,it,expect} from 'vitest';
import {blank,type Product} from '../products/types';
import {draftKey,emptyDraft,loadDraft,saveDraft,isDefinitiveRejection,type StorageLike,type SalePayload} from './draft';
function storage():StorageLike{const m=new Map<string,string>();return {getItem:k=>m.get(k)??null,setItem:(k,v)=>{m.set(k,v);},removeItem:k=>{m.delete(k);}};}
const payload:SalePayload={request_id:'12345678-1234-4234-8234-123456789abc',customer_name:'Client',customer_phone:'',payment_mode:'ESPECES',paid:'150',tendered:'200',lines:[{product:1,packaging:null,quantity:'1',unit_price:'150',discount:'0'}]};
describe('POS recovery',()=>{
 it('persists exact payment and UUID across reloads',()=>{const s=storage();const d={...emptyDraft(),name:'Client',pending:payload};saveDraft(s,draftKey(1),d);expect(loadDraft(s,draftKey(1))).toEqual(d);expect(loadDraft(s,draftKey(2))).toEqual(emptyDraft());});
 it('clears pending on confirmed success',()=>{const s=storage();saveDraft(s,draftKey(1),{...emptyDraft(),pending:payload});saveDraft(s,draftKey(1),emptyDraft());expect(loadDraft(s,draftKey(1)).pending).toBeNull();});
 it('never treats network and generic errors as definitive rejection',()=>{expect(isDefinitiveRejection(new Error('network'))).toBe(false);expect(isDefinitiveRejection({status:500,details:{rejected:true}})).toBe(false);expect(isDefinitiveRejection({status:400,details:{rejected:true}})).toBe(true);});
 it('restores the cart and customer fields',()=>{const s=storage();const product:Product={...blank(1),id:1,name:'Vis',reference:'VIS',quantity:'100',sale_price:'150',unit_name:'PCS',active:true,created_at:'',has_photo:false};const d={...emptyDraft(),rows:[{key:1,product,packaging:null,quantity:'2',price:'150',discount:'0'}],name:'Client',phone:'76000000',pay:'half' as const};saveDraft(s,draftKey(1),d);expect(loadDraft(s,draftKey(1))).toEqual(d);});
 it('does not silently replace a corrupt draft',()=>{const s=storage();s.setItem(draftKey(1),'broken');expect(()=>loadDraft(s,draftKey(1))).toThrow();});
});
