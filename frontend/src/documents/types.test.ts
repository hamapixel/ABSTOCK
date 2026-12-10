import {describe,it,expect} from 'vitest';
import {pdfUrl} from './types';
describe('document formats',()=>{it('requests A5 landscape',()=>{expect(pdfUrl(3,'A5','landscape')).toBe('/api/v1/documents/3/pdf/?paper=A5&orientation=landscape');});it('requests attachment download',()=>{expect(pdfUrl(3,'A4','portrait',true)).toContain('download=1');});});
