import { describe, expect, it } from 'vitest';
import { isOwner, validCode, type User } from './auth';
const seller:User = {id:1,username:'vendeur',phone:null,role:'SELLER',permissions:[],active:true};
describe('auth', () => {
  it('restricts administration to owners', () => {
    expect(isOwner(null)).toBe(false);
    expect(isOwner(seller)).toBe(false);
    expect(isOwner({...seller,role:'OWNER'})).toBe(true);
  });
  it('validates exactly six digits including leading zero', () => {
    expect(validCode('012345')).toBe(true);
    expect(validCode('12345')).toBe(false);
    expect(validCode('12345a')).toBe(false);
  });
});
