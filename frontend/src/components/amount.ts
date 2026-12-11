// Exact integer formatting; regular breakable spaces between digit groups.
export function amountParts(value:string):string[]{
 try{return BigInt(value).toLocaleString('fr-FR').split(/[\s\u202f\u00a0]+/u);}
 catch{return ['—'];}
}
