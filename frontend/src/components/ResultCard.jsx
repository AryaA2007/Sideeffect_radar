import React from "react";
export default function ResultCard({result,onAnother}){
 const medicine=result.drug?(`${result.drug_raw||result.drug} â†’ ${result.drug}`):result.drug_raw?`${result.drug_raw} Â· not in our list yet`:"Medicine not identified";
 return <section className="result-card"><div className="eyebrow">REPORT RECEIVED</div><h2>What the system understood</h2><div className="result-row"><span>Medicine</span><strong>{medicine}</strong></div><div className="result-row"><span>Side effects</span><div>{result.effects.length?result.effects.map((e,i)=><span className="effect-tag" key={i}><b>{e.term}</b><i>{e.phrase}</i></span>):<strong>{result.no_reaction?"No reaction reported":"We couldnâ€™t recognise a side effect in this yet. It has still been saved."}</strong>}</div></div><p className="result-meta">Report #{result.report_id} Â· read by: {result.method}</p><button className="button secondary" onClick={onAnother}>Report another</button></section>;
}
