import {beforeEach,describe,expect,it,vi} from 'vitest';
vi.mock('sweetalert2',()=>({default:{fire:vi.fn()}}));
import Swal from 'sweetalert2';
import {showSuccess,showProblem} from './feedback';
const fire=vi.mocked(Swal.fire);
type Result=ReturnType<typeof Swal.fire>;
describe('SweetAlert2 feedback isolation',()=>{
 beforeEach(()=>fire.mockReset());
 it('accepts a SweetAlert2 thenable without a catch method',async()=>{
  const thenable={then(resolve:(value:unknown)=>void){resolve({isConfirmed:true});}};
  fire.mockReturnValue(thenable as unknown as Result);
  await expect(showSuccess('Versement enregistré','115 000 FCFA')).resolves.toBeUndefined();
  expect(fire).toHaveBeenCalledWith(expect.objectContaining({icon:'success',title:'Versement enregistré',toast:true}));
  await expect(showProblem('Montant invalide')).resolves.toBeUndefined();
  expect(fire).toHaveBeenLastCalledWith(expect.objectContaining({icon:'warning',text:'Montant invalide'}));
 });
 it('does not throw when the notification fails synchronously',async()=>{
  fire.mockImplementation(()=>{throw new Error('Notification indisponible');});
  await expect(showSuccess('Vente enregistrée')).resolves.toBeUndefined();
  await expect(showProblem('Erreur')).resolves.toBeUndefined();
 });
 it('absorbs a rejected notification without propagating a transaction error',async()=>{
  fire.mockImplementation(()=>Promise.reject(new Error('Erreur UI')) as Result);
  await expect(showSuccess('Versement enregistré')).resolves.toBeUndefined();
  await expect(showProblem('Résultat non confirmé')).resolves.toBeUndefined();
 });
});
