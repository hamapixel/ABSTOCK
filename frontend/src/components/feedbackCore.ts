import type {SweetAlertOptions} from 'sweetalert2';

type Fire=(options:SweetAlertOptions)=>PromiseLike<unknown>;

// Run notifications outside the transaction's synchronous call stack.
// Native Promise assimilation supports SweetAlert2's thenable return value.
export function createFeedback(fire:Fire){
 function notify(options:SweetAlertOptions):Promise<void>{
  return Promise.resolve().then(()=>fire(options)).then(()=>undefined,()=>undefined);
 }
 function showSuccess(title:string,text?:string){
  return notify({icon:'success',title,text,toast:true,position:'top-end',timer:2600,timerProgressBar:true,showConfirmButton:false,heightAuto:false,customClass:{popup:'quinca-dialog'}});
 }
 function showProblem(text:string,title='Opération non validée'){
  return notify({icon:'warning',title,text,confirmButtonText:'Compris',heightAuto:false,customClass:{popup:'quinca-dialog'}});
 }
 return {showSuccess,showProblem};
}
