/// <reference types="vite/client" />
import {useEffect,useRef,useState} from 'react';
import {Printer} from 'lucide-react';
import {getDocument,GlobalWorkerOptions} from 'pdfjs-dist';
import workerUrl from 'pdfjs-dist/build/pdf.worker.min.mjs?url';
GlobalWorkerOptions.workerSrc=workerUrl;
type Sheet={url:string;width:number;height:number};
export default function PdfSurface({url,title}:{url:string;title:string}){
 const [sheets,setSheets]=useState<Sheet[]>([]),[ready,setReady]=useState(false),[error,setError]=useState(''),[printError,setPrintError]=useState('');
 const frame=useRef<HTMLIFrameElement>(null);
 useEffect(()=>{
  const controller=new AbortController();let active=true;const objects:string[]=[];let destroy:(()=>Promise<void>)|undefined;let cancelRender:(()=>void)|undefined;
  setSheets([]);setReady(false);setError('');setPrintError('');
  async function load(){
   const response=await fetch(url,{credentials:'same-origin',cache:'no-store',signal:controller.signal});
   if(!response.ok||!response.headers.get('content-type')?.includes('application/pdf'))throw Error('PDF indisponible.');
   const data=new Uint8Array(await response.arrayBuffer());if(!active)return;
   const task=getDocument({data,isEvalSupported:false});destroy=()=>task.destroy();
   const pdf=await task.promise;const result:Sheet[]=[];
   for(let i=1;i<=pdf.numPages;i++){
    if(!active)return;
    const page=await pdf.getPage(i);if(!active)return;
    const actual=page.getViewport({scale:1}),viewport=page.getViewport({scale:3});
    const canvas=document.createElement('canvas');canvas.width=Math.ceil(viewport.width);canvas.height=Math.ceil(viewport.height);
    const ctx=canvas.getContext('2d');if(!ctx)throw Error('Aperçu non disponible sur cet appareil.');
    const params={canvas,canvasContext:ctx,viewport};
    const render=page.render(params);cancelRender=()=>render.cancel();await render.promise;cancelRender=undefined;
    if(!active){canvas.width=0;canvas.height=0;return;}
    const image=await new Promise<Blob>((resolve,reject)=>canvas.toBlob(v=>v?resolve(v):reject(Error('Impossible de préparer la page.')),'image/png'));
    canvas.width=0;canvas.height=0;page.cleanup();if(!active)return;
    const object=URL.createObjectURL(image);objects.push(object);result.push({url:object,width:actual.width,height:actual.height});
    setSheets([...result]);
   }
   if(!active)return;
   const doc=frame.current?.contentDocument;if(!doc)throw Error('Préparation de l’impression impossible.');
   doc.open();doc.write('<!doctype html><html lang="fr"><head><meta charset="utf-8"><title></title></head><body></body></html>');doc.close();
   doc.title=title;
   const first=result[0];if(!first)throw Error('Document vide.');
   const style=doc.createElement('style');style.textContent='@page{size:'+first.width+'pt '+first.height+'pt;margin:0}html,body{margin:0;padding:0;background:#fff}img{display:block;break-inside:avoid;break-after:page;page-break-after:always;margin:0}img:last-child{break-after:auto;page-break-after:auto}';doc.head.append(style);
   const images=result.map(s=>{const img=doc.createElement('img');img.style.width=s.width+'pt';img.style.height=s.height+'pt';img.src=s.url;doc.body.append(img);return img;});
   await Promise.all(images.map(img=>img.decode()));if(active)setReady(true);
  }
  void load().catch(e=>{if(active)setError(e instanceof Error?e.message:'Impossible de préparer le document.');});
  return()=>{active=false;controller.abort();cancelRender?.();void destroy?.().catch(()=>{});objects.forEach(v=>URL.revokeObjectURL(v));};
 },[url,title]);
 function print(){if(!ready)return;setPrintError('');try{const w=frame.current?.contentWindow;if(!w)throw Error();w.focus();w.print();}catch{setPrintError('Impression indisponible sur cet appareil. Téléchargez le PDF.');}}
 return <div className="internal-pdf"><div className="internal-printbar"><button className="primary" disabled={!ready} onClick={print}><Printer size={18}/> Lancer l’impression</button><small aria-live="polite">{ready?sheets.length+' page(s)':error?'Aperçu indisponible':'Préparation des pages…'}</small></div>{error&&<p className="form-error" role="alert">{error} Téléchargez le PDF si nécessaire.</p>}{printError&&<p className="form-error" role="alert">{printError}</p>}<div className="internal-pdf-pages">{sheets.map((s,i)=><img key={s.url} src={s.url} alt={'Page '+(i+1)+' — '+title} style={{width:Math.round(s.width*96/72)+'px'}}/>)}</div><iframe ref={frame} className="internal-print-frame" title="Support d’impression" aria-hidden="true" tabIndex={-1}/></div>
}
