import {useState} from 'react';
import {FileText,Printer} from 'lucide-react';
import {formatMoney} from '../pos/types';
import {labels,type Doc} from './types';
import PrintDialog from './PrintDialog';
import Preview from './Preview';
export default function DocumentDetail({doc,onBack}:{doc:Doc;onBack:()=>void}){
 const [printing,setPrinting]=useState(false);
 return <section className="card document-detail"><div className="section-top"><div><h2><FileText size={20}/> {labels[doc.kind]} · {doc.reference}</h2><p className="muted">{doc.customer_name||'Client comptant'} · {new Date(doc.issued_at).toLocaleString('fr-FR')}</p></div><div className="product-actions"><button className="primary" onClick={()=>setPrinting(true)}><Printer size={18}/> Imprimer</button><button className="secondary" onClick={onBack}>Retour</button></div></div>
 <div className="document-detail-lines"><div className="document-detail-row document-detail-head"><span>Désignation</span><span>Qté / unité</span><span>P.U.</span><span>Remise</span><span>Montant</span></div>{doc.snapshot.rows.map((r,i)=><div key={i} className="document-detail-row"><strong>{r.name}</strong><span>{r.quantity} {r.unit}</span><span>{formatMoney(r.price)}</span><span>{formatMoney(r.discount)}</span><strong>{formatMoney(r.total)}</strong></div>)}</div><div className="debt-summary"><div><small>Total du document</small><strong>{formatMoney(doc.total)}</strong></div>{doc.snapshot.paid!=null&&<div><small>Payé à l’émission</small><strong>{formatMoney(doc.snapshot.paid)}</strong></div>}{doc.snapshot.remaining!=null&&<div><small>Reste à l’émission</small><strong>{formatMoney(doc.snapshot.remaining)}</strong></div>}</div>
 {printing&&<PrintDialog onClose={()=>setPrinting(false)}><Preview doc={doc} onBack={()=>setPrinting(false)}/></PrintDialog>}</section>
}
