import Swal from 'sweetalert2';
import type { Product } from './types';
export function archiveOptions(p: Pick<Product,'name'|'active'>) {
  return {
    title: p.active ? 'Archiver le produit ?' : 'Réactiver le produit ?',
    text: p.active ? p.name + ' — Son historique et son stock sont conservés.' : p.name + ' — Il sera de nouveau visible dans le catalogue actif.',
    icon: p.active ? 'warning' as const : 'question' as const,
    showCancelButton: true,
    confirmButtonText: p.active ? 'Archiver' : 'Réactiver',
    cancelButtonText: 'Annuler',
    confirmButtonColor: p.active ? '#b91c1c' : '#047857',
    cancelButtonColor: '#475569',
    focusCancel: true,
    reverseButtons: true,
    heightAuto: false,
    customClass: { popup: 'quinca-dialog' },
  };
}
export async function confirmArchive(p: Pick<Product,'name'|'active'>) {
  return (await Swal.fire(archiveOptions(p))).isConfirmed;
}
export function showArchiveSuccess(archived:boolean) {
  return Swal.fire({
    icon: 'success',
    title: archived ? 'Produit archivé' : 'Produit réactivé',
    toast: true,
    position: 'top-end',
    timer: 2400,
    timerProgressBar: true,
    showConfirmButton: false,
    heightAuto: false,
    customClass: { popup: 'quinca-dialog' },
  });
}
