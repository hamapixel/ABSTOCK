import {describe,it,expect} from 'vitest';
import {amountParts} from './amount';
describe('metric amount',()=>{it('preserves millions and billions without abbreviations',()=>{expect(amountParts('1234567890')).toEqual(['1','234','567','890']);});it('preserves the sign and all 24 digits',()=>{expect(amountParts('-999999999999999999999999')).toEqual(['-999','999','999','999','999','999','999','999']);});it('handles zero and invalid input',()=>{expect(amountParts('0')).toEqual(['0']);expect(amountParts('x')).toEqual(['—']);});});
