export type Unit={id:number;name:string;fractional:boolean};
export type Packaging={id?:number;name:string;factor:string;purchase_price:string;sale_price:string;active:boolean};
export type Draft={name:string;reference:string;barcode:string;category:string;description:string;unit:number|null;purchase_price:string;sale_price:string;quantity:string;threshold:string;packagings:Packaging[]};
export type Product=Draft&{id:number;unit_name:string;active:boolean;created_at:string;has_photo:boolean};
export type Page={count:number;next:string|null;previous:string|null;results:Product[]};
export const blank=(unit:number|null=null):Draft=>({name:'',reference:'',barcode:'',category:'',description:'',unit,purchase_price:'',sale_price:'',quantity:'0',threshold:'0',packagings:[]});
export const blankPackage=():Packaging=>({name:'',factor:'',purchase_price:'',sale_price:'',active:true});
export function draftFrom(p:Product):Draft{return {...blank(p.unit),name:p.name,reference:p.reference,barcode:p.barcode??'',category:p.category,description:p.description,purchase_price:p.purchase_price,sale_price:p.sale_price,quantity:p.quantity,threshold:p.threshold,packagings:p.packagings.map(x=>({...x}))};}
export function duplicate(d:Draft):Draft{return {...d,name:'',reference:'',barcode:'',packagings:d.packagings.map(({id,...p})=>({...p}))};}
export function editPayload(d:Draft){const {quantity,unit,...rest}=d;return rest;}
export const money=(n:string)=>Number(n).toLocaleString('fr-FR')+' FCFA';
export const quantity=(n:string)=>Number(n).toLocaleString('fr-FR',{maximumFractionDigits:3});
