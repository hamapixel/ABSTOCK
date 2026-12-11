import {useEffect,useRef,type ReactNode} from 'react';
import {createPortal} from 'react-dom';
export default function PrintDialog({children,onClose}:{children:ReactNode;onClose:()=>void}){
 const ref=useRef<HTMLDialogElement>(null);
 useEffect(()=>{const d=ref.current;d?.showModal();return()=>{d?.close();};},[]);
 return createPortal(<dialog ref={ref} className="print-dialog" aria-label="Aperçu avant impression" onCancel={e=>{e.preventDefault();onClose();}}>{children}</dialog>,document.body);
}
