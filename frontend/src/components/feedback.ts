import Swal from 'sweetalert2';
export function showSuccess(title:string,text?:string){
 void Swal.fire({icon:'success',title,text,toast:true,position:'top-end',timer:2600,timerProgressBar:true,showConfirmButton:false,heightAuto:false,customClass:{popup:'quinca-dialog'}}).catch(()=>{});
}
export function showProblem(text:string,title='Opération non validée'){
 void Swal.fire({icon:'warning',title,text,confirmButtonText:'Compris',heightAuto:false,customClass:{popup:'quinca-dialog'}}).catch(()=>{});
}
