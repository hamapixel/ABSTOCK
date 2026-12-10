import {describe,it,expect} from 'vitest';
import {blank,blankPackage,duplicate,editPayload} from './types';
describe('product draft',()=>{
 it('duplicates without identifiers',()=>{const d={...blank(1),name:'Vis',reference:'X',barcode:'123',packagings:[{...blankPackage(),id:3,name:'Boîte'}]};const copy=duplicate(d);expect(copy.name).toBe('');expect(copy.reference).toBe('');expect(copy.barcode).toBe('');expect(copy.packagings[0].id).toBeUndefined();expect(d.packagings[0].id).toBe(3);});
 it('does not modify stock or reference unit when editing',()=>{expect(editPayload(blank(1))).not.toHaveProperty('quantity');expect(editPayload(blank(1))).not.toHaveProperty('unit');});
});
