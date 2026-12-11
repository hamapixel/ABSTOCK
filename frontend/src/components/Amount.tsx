import {amountParts} from './amount';
export default function Amount({value}:{value:string}){
 const parts=amountParts(value);
 return <strong className="metric-amount" title={parts.join(' ')+' FCFA'}><span className="metric-number">{parts.map((part,i)=><span key={i}>{i>0?' ':''}<span className="metric-group">{part}</span></span>)}</span><span className="metric-currency">FCFA</span></strong>;
}
