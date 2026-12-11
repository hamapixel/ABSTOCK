import {lazy,Suspense} from 'react';
const Surface=lazy(()=>import('./PdfSurface'));
export default function InternalPdf({url,title}:{url:string;title:string}){return <Suspense fallback={<p className="muted">Chargement de l’aperçu…</p>}><Surface key={url} url={url} title={title}/></Suspense>;}
