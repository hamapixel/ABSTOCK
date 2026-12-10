export type Kind='INVOICE'|'QUOTE'|'PROFORMA';
export const labels:Record<Kind,string>={INVOICE:'Facture',QUOTE:'Devis',PROFORMA:'Proforma'};
export type DocSummary={id:number;kind:Kind;reference:string;sale:number|null;customer_name:string;total:string;issued_at:string};
export type Doc=DocSummary&{has_logo:boolean;has_header:boolean;snapshot:{shop:{name:string};rows:{name:string;unit:string;quantity:string;price:string;discount:string;total:string}[];paid:string|null;remaining:string|null;subtotal:string;discount:string;customer_phone:string;note:string;valid_until:string|null}};
export type Paper='A4'|'A5';
export type Orientation='portrait'|'landscape';
export function pdfUrl(id:number,paper:Paper,orientation:Orientation,download=false){return '/api/v1/documents/'+id+'/pdf/?'+new URLSearchParams({paper,orientation,...(download?{download:'1'}:{})});}
