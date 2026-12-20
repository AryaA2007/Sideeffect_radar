import React from "react";
import {useState} from "react";
import {submitReport} from "../api.js";
import ResultCard from "../components/ResultCard.jsx";
const examples=[
 {label:"Stomach upset",medicine:"Don't know",text:"metformin lene ke baad pet kharab rehta hai"},
 {label:"Dizziness",medicine:"Dolo 650",text:"Dolo lene ke baad chakkar aa raha tha"},
 {label:"Negation",medicine:"Crocin",text:"chakkar nahi aaya bas sar dard hua"},
 {label:"No reaction",medicine:"Telma",text:"koi side effect nahi hua"}
];
export default function Report(){
 const source=new URLSearchParams(window.location.search).get("source")||"web";
 const [consent,setConsent]=useState(false),[medicine,setMedicine]=useState(""),[text,setText]=useState(""),[busy,setBusy]=useState(false),[error,setError]=useState(""),[result,setResult]=useState(null);
 function example(e){setMedicine(e.medicine);setText(e.text);setError("");setResult(null);}
 async function submit(ev){ev.preventDefault();setBusy(true);setError("");try{setResult(await submitReport({consent,medicine,text,source}));}catch(e){setError(e.message);}finally{setBusy(false);}}
 function reset(){setConsent(false);setMedicine("");setText("");setResult(null);setError("");}
 return <div className="report-layout"><section className="report-main"><div className="eyebrow">ANONYMOUS SIDE-EFFECT REPORTING</div><h1>Tell us about a side effect</h1><p className="intro">In your own words. Hinglish, Hindi or English.</p><div className="privacy-note">Anonymous. We don't collect your name, email, phone or location. This is a student research project, not medical advice. If you feel seriously unwell, see a doctor.</div><div className="examples"><span className="field-label">TRY AN EXAMPLE</span>{examples.map(e=><button type="button" className="chip" key={e.label} onClick={()=>example(e)}>{e.label}</button>)}</div><form onSubmit={submit}><label className="consent"><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)} disabled={busy}/><span>I am 18 or older and agree that my anonymous answer can be used for research.</span></label><label className="field-label" htmlFor="medicine">Medicine name</label><input id="medicine" value={medicine} onChange={e=>setMedicine(e.target.value)} placeholder="e.g. Dolo 650, Metformin, or Don't know" disabled={busy}/><label className="field-label" htmlFor="description">What happened after taking it?</label><textarea id="description" rows="5" value={text} onChange={e=>setText(e.target.value)} placeholder="metformin lene ke baad pet kharab rehta hai" disabled={busy}/><div className="counter">{text.trim().length<8?"8 characters minimum":`${text.trim().length} characters`}</div>{error&&<p className="error">{error}</p>}<button className="button" disabled={busy||!consent||!medicine.trim()||text.trim().length<8}>{busy?"Checking...":"Submit"}</button></form></section>{result?<ResultCard result={result} onAnother={reset}/>:<aside className="side-note"><span className="eyebrow">WHY THIS MATTERS</span><h2>Small reports can reveal bigger patterns.</h2><p>Your anonymous experience helps researchers understand which side effects people are reporting and whether unusual patterns are emerging.</p><div className="note-rule"></div><p className="muted">This project does not diagnose conditions or recommend changes to medication.</p></aside>}</div>;
}
