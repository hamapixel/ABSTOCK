import {useEffect,useState} from 'react';
import {Download} from 'lucide-react';
import Swal from 'sweetalert2';
import {installationEvent,isInstalled,subscribeInstallation,clearInstallation} from './register';
export default function Install(){
 const [installed,setInstalled]=useState(isInstalled);
 useEffect(()=>subscribeInstallation(()=>setInstalled(isInstalled())),[]);
 async function install(){
  const event=installationEvent();
  if(event){let accepted=false;try{await event.prompt();accepted=(await event.userChoice).outcome==='accepted';}catch{}finally{clearInstallation(accepted);}return;}
  await Swal.fire({title:'Installer QuincaPro',text:'Sur Chrome ou Edge : menu du navigateur, puis Installer l’application. Sur iPhone : Safari, Partager, puis Sur l’écran d’accueil. Une connexion sécurisée est nécessaire.',icon:'info',confirmButtonText:'Compris',heightAuto:false,customClass:{popup:'quinca-dialog'}});
 }
 if(installed)return null;
 return <button className="icon-button" aria-label="Installer QuincaPro" title="Installer QuincaPro" onClick={()=>void install()}><Download size={19}/></button>;
}
