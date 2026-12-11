import {useEffect,useState} from 'react';
import {Download,FileText,ImagePlus} from 'lucide-react';
import {pdfUrl,labels,type Doc,type Paper,type Orientation} from './types';
import InternalPdf from './InternalPdf';
import {formatMoney} from '../pos/types';
import Swal from 'sweetalert2';
import {request,errorText} from '../products/client';
export default function Preview({doc,onBack}:{doc:Doc;onBack:()=>void}){
 const [current,setCurrent]=useState(doc),[branding,setBranding]=useState<{has_logo:boolean;has_header:boolean}|null>(null),[version,setVersion]=useState(0),[busy,setBusy]=useState(false),[notice,setNotice]=useState(''),[actionError,setActionError]=useState('');
 useEffect(()=>{setCurrent(doc);setNotice('');setActionError('');const c=new AbortController();request<{has_logo:boolean;has_header:boolean}>('documents/settings/','GET',undefined,c.signal).then(v=>{if(!c.signal.aborted)setBranding(v);}).catch(e=>{if(!c.signal.aborted)setActionError(errorText(e));});return()=>c.abort();},[doc]);
 const canComplete=!!branding&&((branding.has_logo&&!current.has_logo)||(branding.has_header&&!current.has_header));
 async function complete(){if(busy||!canComplete)return;setBusy(true);setActionError('');setNotice('');try{const c=await Swal.fire({title:'Ajouter les images manquantes ?',text:'Le logo et l’en-tête enregistrés dans les paramètres seront ajoutés si absents. Le numéro, les montants et les images déjà présentes restent inchangés.',icon:'question',showCancelButton:true,confirmButtonText:'Appliquer',cancelButtonText:'Annuler',focusCancel:true,heightAuto:false,customClass:{popup:'quinca-dialog'}});if(!c.isConfirmed)return;setCurrent(await request<Doc>('documents/'+doc.id+'/branding/','POST',{confirm:true}));setVersion(v=>v+1);setNotice('Présentation actualisée.');}catch(e){setActionError(errorText(e));}finally{setBusy(false);}}
 const [paper,setPaper]=useState<Paper>('A4'),[orientation,setOrientation]=useState<Orientation>('portrait');
 const url=pdfUrl(doc.id,paper,orientation);

 return <section className="card document-preview"><div className="section-top"><div><h2><FileText size={20}/> {labels[doc.kind]} · {doc.reference}</h2><p className="muted">{doc.customer_name||'Client comptant'} · {formatMoney(doc.total)}</p></div><div className="product-actions">{canComplete&&<button className="secondary" disabled={busy} onClick={complete}><ImagePlus size={17}/> Appliquer le logo / en-tête</button>}<button className="secondary" disabled={busy} onClick={onBack}>Retour</button></div></div><div className="document-toolbar form-stack"><label>Format<select value={paper} onChange={e=>setPaper(e.target.value as Paper)}><option>A4</option><option>A5</option></select></label><label>Orientation<select value={orientation} onChange={e=>setOrientation(e.target.value as Orientation)}><option value="portrait">Portrait</option><option value="landscape">Paysage</option></select></label><a className="primary" href={pdfUrl(doc.id,paper,orientation,true)}><Download size={17}/> PDF</a></div>{actionError&&<p className="form-error" role="alert">{actionError}</p>}{notice&&<p className="form-success" role="status">{notice}</p>}{canComplete&&<p className="muted">Ce document ne contient pas toutes les images configurées. Vous pouvez compléter sa présentation sans modifier la vente.</p>}<InternalPdf key={url+version} url={url} title={doc.reference}/></section>
}
