import {describe,it,expect} from 'vitest';
import {calculate,baseQty,payment,uuid,type CartLine} from './types';
import {blank,type Product} from '../products/types';
const p:Product={...blank(1),id:1,name:'Vis',reference:'V1',quantity:'100',unit_name:'PCS',active:true,created_at:'',has_photo:false,packagings:[{id:3,name:'Boîte',factor:'10',purchase_price:'1000',sale_price:'1500',active:true}]};
const r:CartLine={key:1,product:p,packaging:3,quantity:'2',price:'1500',discount:'100'};
describe('POS exact amounts',()=>{
 it('computes quantity and total',()=>{expect(baseQty(r)).toBe(20000n);expect(calculate([r]).total).toBe(2900n);});
 it('checks combined quantity across packagings',()=>{expect(()=>calculate([r,{...r,key:2,packaging:null,quantity:'81'}])).toThrow('Stock insuffisant');});
 it('rejects excess discount',()=>{expect(()=>calculate([{...r,discount:'3001'}])).toThrow('Remise');});
 it('uses exact half and fractional rounding',()=>{expect(payment(101n,'half','')).toBe(50n);expect(calculate([{...r,packaging:null,quantity:'0.125',price:'100',discount:'0'}]).total).toBe(13n);});
});
