export type InstallEvent=Event&{prompt:()=>Promise<void>;userChoice:Promise<{outcome:'accepted'|'dismissed'}>};
let available:InstallEvent|null=null;
let installed=false;
const listeners=new Set<()=>void>();
function emit(){for(const fn of listeners)fn();}
export function installationEvent(){return available;}
export function isInstalled(){return installed||window.matchMedia('(display-mode: standalone)').matches||!!(navigator as Navigator&{standalone?:boolean}).standalone;}
export function subscribeInstallation(fn:()=>void){listeners.add(fn);return ()=>{listeners.delete(fn);};}
export function clearInstallation(accepted:boolean){available=null;if(accepted)installed=true;emit();}
export function registerPwa(){
 window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();available=e as InstallEvent;emit();});
 window.addEventListener('appinstalled',()=>clearInstallation(true));
 if(!window.isSecureContext||!('serviceWorker' in navigator))return;
 const start=()=>{void navigator.serviceWorker.register('/sw.js').catch(()=>{});};
 if(document.readyState==='complete')start();else window.addEventListener('load',start,{once:true});
}
