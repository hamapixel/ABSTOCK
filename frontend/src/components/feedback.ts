import Swal,{type SweetAlertOptions} from 'sweetalert2';

// SweetAlert2 may return a thenable rather than a native Promise.
// Await inside try/catch to isolate UI failures from completed business operations.
async function notify(options:SweetAlertOptions):Promise<void>{
 try{await Swal.fire(options);}catch{/* A notification failure must never invalidate a saved operation. */}
}
export function showSuccess(title:string,text?:string){
 return notify({icon:'success',title,text,toast:true,position:'top-end',timer:2600,timerProgressBar:true,showConfirmButton:false,heightAuto:false,customClass:{popup:'quinca-dialog'}});
}
export function showProblem(text:string,title='Opération non validée'){
 return notify({icon:'warning',title,text,confirmButtonText:'Compris',heightAuto:false,customClass:{popup:'quinca-dialog'}});
}
