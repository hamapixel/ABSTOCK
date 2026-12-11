import {useState} from 'react';
import {Download,Truck} from 'lucide-react';
import {money} from '../products/types';
import type {Movement} from './types';
import InternalPdf from '../documents/InternalPdf';
export default function PurchasePreview({movement,onBack}:{movement:Movement;onBack:()=>void}){
 const [paper,setPaper]=useState('A4'),[orientation,setOrientation]=useState('portrait');
 const url='/api/v1/stock/purchases/'+movement.id+'/pdf/?'+new URLSearchParams({paper,orientation});
 return <section className="card document-preview"><div className="section-top"><div><h2><Truck size={20}/> Aperçu · Bon d’approvisionnement</h2><p className="muted">{movement.reference} · {money(movement.total)}</p></div><button className="secondary" onClick={onBack}>Fermer</button></div><div className="document-toolbar form-stack"><label>Format<select value={paper} onChange={e=>setPaper(e.target.value)}><option>A4</option><option>A5</option></select></label><label>Orientation<select value={orientation} onChange={e=>setOrientation(e.target.value)}><option value="portrait">Portrait</option><option value="landscape">Paysage</option></select></label><a className="secondary" href={url+'&download=1'}><Download size={17}/> PDF</a></div><InternalPdf url={url} title={movement.reference}/></section>
}
