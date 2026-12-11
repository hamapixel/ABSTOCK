import {useEffect,useRef,useState} from 'react';
import {Download,CheckCircle2} from 'lucide-react';
import Swal from 'sweetalert2';
import {installationEvent,isInstalled,subscribeInstallation,clearInstallation} from './register';
import './install.css';

export default function Install(){
 const [installed,setInstalled]=useState(isInstalled),[busy,setBusy]=useState(false);
 const lock=useRef(false);
 useEffect(()=>subscribeInstallation(()=>setInstalled(isInstalled())),[]);
 async function install(){
  if(lock.current||isInstalled())return;
  lock.current=true;setBusy(true);
  try{
   const event=installationEvent();
   if(event){
    let accepted=false;
    try{await event.prompt();accepted=(await event.userChoice).outcome==='accepted';}
    catch{await instructions();}
    finally{clearInstallation(accepted);}
   }else await instructions();
  }finally{lock.current=false;setBusy(false);}
 }
 async function instructions(){
  await Swal.fire({title:'Installer QuincaPro',text:'Sur Chrome ou Edge : menu du navigateur, puis Installer l’application. Sur iPhone : Safari, Partager, puis Sur l’écran d’accueil. Une connexion HTTPS (ou localhost) est nécessaire.',icon:'info',confirmButtonText:'Compris',heightAuto:false,customClass:{popup:'quinca-dialog'}});
 }
 return <section className="card install-panel" aria-label="Installation de QuincaPro">
  <div className="install-identity"><img src="/icon-192.png" alt="" width={48} height={48}/><div><h2>Application QuincaPro</h2><p>Version 1.0 · BG DIGIT</p></div></div>
  <div className="install-action"><p>{installed?'QuincaPro est installée sur cet appareil.':'Installez QuincaPro pour y accéder directement depuis votre appareil.'}</p>
   {installed?<span className="install-status" role="status"><CheckCircle2 size={18}/> Application installée</span>:<button type="button" className="primary" disabled={busy} onClick={()=>void install()}><Download size={18}/> Installer l’application</button>}
  </div>
 </section>;
}
