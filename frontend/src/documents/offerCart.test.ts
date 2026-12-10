import {describe,it,expect} from 'vitest';
import {blank,type Product} from '../products/types';
import {addOfferProduct,offerTotals,stepQuantity} from './offerCart';
const p:Product={...blank(1),id:1,name:'Câble',reference:'C1',unit_name:'Mètre',active:true,quantity:'0',sale_price:'700',created_at:'',has_photo:false};
describe('offer cart',()=>{
 it('combines repeated clicks on an unchanged article',()=>{const rows=addOfferProduct(addOfferProduct([],p,1),p,2);expect(rows).toHaveLength(1);expect(rows[0].quantity).toBe('2');expect(offerTotals(rows).total).toBe(1400n);});
 it('permits quotes for out of stock products',()=>{expect(offerTotals(addOfferProduct([],p,1)).total).toBe(700n);});
 it('does not combine different prices or discounts',()=>{const rows=addOfferProduct([],p,1);rows[0].discount='50';expect(addOfferProduct(rows,p,2)).toHaveLength(2);expect(offerTotals(rows).total).toBe(650n);});
 it('adjusts quantities without floating point errors',()=>{expect(stepQuantity('1.125',1)).toBe('2.125');expect(stepQuantity('2.125',-1)).toBe('1.125');expect(stepQuantity('1',-1)).toBe('1');});
});
