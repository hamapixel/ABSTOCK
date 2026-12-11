import {describe,expect,it} from 'vitest';
import type {SweetAlertOptions} from 'sweetalert2';
import {createFeedback} from './feedbackCore';

describe('SweetAlert2 feedback isolation',()=>{
 it('accepts a SweetAlert2 thenable without a catch method',async()=>{
  const calls:SweetAlertOptions[]=[];
  const thenable={then(resolve:(value:unknown)=>void){resolve({isConfirmed:true});}};
  const {showSuccess,showProblem}=createFeedback(options=>{
   calls.push(options);
   return thenable as unknown as PromiseLike<unknown>;
  });
  await showSuccess('Versement enregistré','115 000 FCFA');
  expect(calls[0]).toMatchObject({icon:'success',title:'Versement enregistré',toast:false,position:'center',showConfirmButton:true,confirmButtonText:'OK'});
  await showProblem('Montant invalide');
  expect(calls[1]).toMatchObject({icon:'warning',text:'Montant invalide',toast:false,position:'center'});
 });
 it('does not throw when the notification fails synchronously',async()=>{
  let calls=0;
  const {showSuccess,showProblem}=createFeedback(()=>{calls++;throw new Error('Notification indisponible');});
  const a=showSuccess('Vente enregistrée');
  expect(calls).toBe(0);
  expect(await a).toBeUndefined();
  expect(await showProblem('Erreur')).toBeUndefined();
  expect(calls).toBe(2);
 });
 it('absorbs rejected notifications without propagating a transaction error',async()=>{
  let calls=0;
  const {showSuccess,showProblem}=createFeedback(()=>{calls++;return Promise.reject(new Error('Erreur UI'));});
  expect(await showSuccess('Versement enregistré')).toBeUndefined();
  expect(await showProblem('Résultat non confirmé')).toBeUndefined();
  expect(calls).toBe(2);
 });
});
