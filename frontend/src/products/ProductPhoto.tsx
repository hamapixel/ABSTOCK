import {useState,type FormEvent} from 'react';
import {Camera,ImagePlus,Trash2} from 'lucide-react';
import Swal from 'sweetalert2';
import {request,errorText} from './client';
import type {Product} from './types';
export default function ProductPhoto({product,onChange}:{product:Product;onChange:(hasPhoto:boolean)=>void}){
 const [file,setFile]=useState<File|null>(null),[version,setVersion]=useState(0),[busy,setBusy]=useState(false),[error,setError]=useState('');
 async function upload(e:FormEvent){e.preventDefault();if(!file||busy)return;setBusy(true);setError('');
 try{const fd=new FormData();fd.append('file',file);await request('products/'+product.id+'/photo/','POST',fd);setVersion(x=>x+1);setFile(null);onChange(true);}catch(e){setError(errorText(e));}finally{setBusy(false);}}
 async function remove(){if(busy)return;setBusy(true);setError('');try{const result=await Swal.fire({title:'Retirer la photo ?',text:'Le produit reste enregistré.',icon:'warning',showCancelButton:true,confirmButtonText:'Retirer',cancelButtonText:'Annuler',focusCancel:true,heightAuto:false,customClass:{popup:'quinca-dialog'}});if(!result.isConfirmed)return;await request('products/'+product.id+'/photo/','DELETE');onChange(false);}catch(e){setError(errorText(e));}finally{setBusy(false);}}
 return <section className="photo-panel">
 {product.has_photo?<img className="photo-preview" alt={'Photo de '+product.name} src={'/api/v1/products/'+product.id+'/photo/?v='+version}/>:<div className="photo-preview photo-empty"><Camera size={30}/></div>}
 <form className="photo-controls" onSubmit={upload}><strong>Photo facultative</strong><input key={version} aria-label="Choisir une photo" type="file" accept="image/jpeg,image/png,image/webp" disabled={busy} onChange={e=>setFile(e.target.files?.[0]??null)}/><small className="muted">JPG, PNG ou WEBP · 5 Mo maximum</small><div className="product-actions"><button className="secondary" disabled={!file||busy}><ImagePlus size={17}/> {busy?'Traitement…':product.has_photo?'Remplacer':'Ajouter'}</button>{product.has_photo&&<button type="button" className="secondary danger" disabled={busy} onClick={remove}><Trash2 size={17}/> Retirer</button>}</div>{error&&<p className="form-error" role="alert">{error}</p>}</form>
 </section>
}
