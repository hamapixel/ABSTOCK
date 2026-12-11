import {useState} from 'react';
import {Printer} from 'lucide-react';
import {request,errorText} from '../products/client';
import type {Doc} from './types';
import Preview from './Preview';
import PrintDialog from './PrintDialog';
export default function InvoiceLink({saleId}:{saleId:number}){
 const [doc,setDoc]=useState<Doc|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('');
 async function open(){setBusy(true);setError('');try{setDoc(await request<Doc>('sales/'+saleId+'/invoice/'));}catch(e){setError(errorText(e));}finally{setBusy(false);}}
 return <div className="document-invoice-link">{error&&<p className="form-error">{error}</p>}{doc?<PrintDialog onClose={()=>setDoc(null)}><Preview doc={doc} onBack={()=>setDoc(null)}/></PrintDialog>:<button className="primary" onClick={open} disabled={busy}><FileText size={18}/> {busy?'Chargement…':'Imprimer la facture'}</button>}</div>
}
