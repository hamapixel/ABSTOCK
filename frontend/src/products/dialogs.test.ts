import { describe, expect, it } from 'vitest';
import { archiveOptions } from './dialogs';
describe('product archive confirmation', () => {
  it('requires explicit archive confirmation with cancel focused', () => {
    const o=archiveOptions({name:'Ampoule',active:true});
    expect(o.confirmButtonText).toBe('Archiver');
    expect(o.showCancelButton).toBe(true);
    expect(o.focusCancel).toBe(true);
    expect(o.text).toContain('Ampoule');
  });
  it('uses reactivation wording for archived products', () => {
    expect(archiveOptions({name:'Ampoule',active:false}).confirmButtonText).toBe('Réactiver');
  });
});
