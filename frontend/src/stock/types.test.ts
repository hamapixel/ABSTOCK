import {describe,it,expect} from 'vitest';
import {baseQuantity,estimate,inputLines,paidAmount,type DraftLine} from './types';
import {blank,type Product} from '../products/types';
const p:Product={...blank(1),id:1,name:'Vis',reference:'V1',quantity:'100',unit_name:'PCS',active:true,created_at:'',has_photo:false,packagings:[{id:3,name:'Boîte',factor:'100',purchase_price:'5000',sale_price:'6000',active:true}]};
const r:DraftLine={key:1,product:p,packaging:3,quantity:'2',unit_cost:'5000'};
describe('stock drafts',()=>{
 it('converts packaging without multiplying purchase price again',()=>{expect(baseQuantity(r)).toBe(200);expect(estimate([r])).toBe(10000);});
 it('includes expected stock for counts',()=>{expect(inputLines([r],'COUNT')[0]).toEqual({product:1,packaging:null,quantity:'2',expected:'100'});});
 it('rounds half down in whole FCFA',()=>{expect(paidAmount(101,'half','')).toBe(50);expect(paidAmount(101,'credit','')).toBe(0);});
});

import {movementLabel,manualReasons} from './types';
describe('stock labels',()=>{
 it('distinguishes purchases, manual exits and automated sale movements',()=>{expect(movementLabel('IN','ACHAT')).toBe('Approvisionnement');expect(movementLabel('OUT','CASSE')).toBe('Sortie exceptionnelle');expect(movementLabel('OUT','VENTE')).toBe('Vente POS');expect(movementLabel('IN','RETOUR_VENTE')).toBe('Retour client');});
 it('keeps automatic reasons out of manual forms',()=>{expect(manualReasons('IN').map(([k])=>k)).not.toContain('RETOUR_VENTE');expect(manualReasons('OUT').map(([k])=>k)).not.toContain('VENTE');});
});
