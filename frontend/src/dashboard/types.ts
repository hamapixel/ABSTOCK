import type {Summary as Finance} from '../finance/types';
import type {Summary as Stock} from '../stock/types';
export type Alert={id:number;name:string;reference:string;quantity:string;threshold:string;unit:string;status:'out'|'low'};
export type Day={date:string;sales:string;expenses:string};
export type Recent={id:number;reference:string;name:string;total:string;created_at:string;cancelled?:boolean};
export type DashboardData={start:string|null;end:string|null;finance:Finance;stock:Stock;trends:Day[];top:{id:number;name:string;revenue:string}[];alerts:Alert[];unread:number;sales_count:number;recent_sales:Recent[];recent_purchases:Recent[]};
export function abs(v:bigint){return v<0n?-v:v;}
export function chartMax(days:Day[]){return days.reduce((m,d)=>[abs(BigInt(d.sales)),abs(BigInt(d.expenses))].reduce((a,b)=>a>b?a:b,m),1n);}
export function barPercent(value:string,max:bigint){return max>0n?Number(abs(BigInt(value))*10000n/max)/100:0;}
export const dateLabel=(value:string)=>value.slice(8,10)+'/'+value.slice(5,7);
