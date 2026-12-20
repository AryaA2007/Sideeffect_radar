const API = import.meta.env.VITE_API_URL || "http://localhost:8000";
const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";
async function call(path, options = {}) {
 let res;
 try { res = await fetch(API + path, { headers: { "Content-Type": "application/json" }, ...options }); }
 catch { throw new Error("Can't reach the server. Is the backend running?"); }
 const data = await res.json().catch(() => ({}));
 if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Please check the form");
 return data;
}
const wait = ms => new Promise(r => setTimeout(r, ms));
const nowIso = () => new Date().toISOString().replace(/\\.\\d+Z$/, "Z");
let mockId = 600;
const rules = [
 { words:["chakkar","chakar","sir ghoom"], phrase:"chakkar", term:"Dizziness" },
 { words:["sir dard","sar dard","sir mein dard"], phrase:"sir dard", term:"Headache" },
 { words:["pet kharab"], phrase:"pet kharab", term:"Abdominal discomfort" },
 { words:["khujli","itching"], phrase:"khujli", term:"Itching" },
 { words:["ulti"], phrase:"ulti", term:"Vomiting" }
];
const drugMap = { dolo:"Paracetamol", crocin:"Paracetamol", paracetamol:"Paracetamol", metformin:"Metformin", glycomet:"Metformin", telma:"Telmisartan" };
function mockExtract(text, medicine) {
 const t=text.toLowerCase(), found=Object.keys(drugMap).find(k=>t.includes(k)||medicine.toLowerCase().includes(k));
 const effects=rules.filter(r=>r.words.some(w=>t.includes(w)&&!t.includes(w+" nahi"))).map(r=>({phrase:r.phrase,term:r.term}));
 const no_reaction=effects.length===0 && /koi side effect nahi|kuch nahi hua/.test(t);
 const unknown=["","don't know","dont know"].includes(medicine.trim().toLowerCase());
 return {report_id:++mockId,created_at:nowIso(),drug_raw:found||(unknown?null:medicine.trim()),drug:found?drugMap[found]:null,effects,no_reaction,method:"dictionary"};
}
let mockReports=[
 {report_id:506,created_at:"2026-12-19T09:40:00Z",text:"Dolo lene ke baad chakkar aa raha tha",drug:"Paracetamol",effects:["Dizziness"],no_reaction:false,source:"qr"},
 {report_id:505,created_at:"2026-12-19T07:40:00Z",text:"Telma ke baad sir mein halka dard hua",drug:"Telmisartan",effects:["Headache"],no_reaction:false,source:"web"},
 {report_id:504,created_at:"2026-12-19T05:40:00Z",text:"Metformin li thi, koi side effect nahi hua",drug:"Metformin",effects:[],no_reaction:true,source:"synthetic"}
];
export async function getHealth(){return USE_MOCK?{status:"ok",demo_data:true}:call("/health");}
export async function submitReport({consent,medicine,text,source="web"}){
 if(USE_MOCK){await wait(500);if(!consent)throw new Error("Consent is required");if(!medicine.trim())throw new Error("Please enter the medicine name, or Don't know");if(text.trim().length<8)throw new Error("Please describe what happened in a little more detail");const r=mockExtract(text,medicine);mockReports.unshift({report_id:r.report_id,created_at:r.created_at,text,drug:r.drug,effects:r.effects.map(e=>e.term),no_reaction:r.no_reaction,source});return r;}
 return call("/report",{method:"POST",body:JSON.stringify({consent,medicine,text,source})});
}
export async function getReports(limit=20){return USE_MOCK?{items:mockReports.slice(0,limit)}:call(`/reports?limit=${limit}`);}
export async function getDrugs(){return USE_MOCK?{items:[{drug:"Paracetamol",reports:63},{drug:"Metformin",reports:31},{drug:"Telmisartan",reports:24}]}:call("/drugs");}
export async function getSources(){return USE_MOCK?{items:[{source:"synthetic",reports:506},{source:"qr",reports:3},{source:"web",reports:2}]}:call("/sources");}
export async function getSignals(drug=null,days=30){
 if(USE_MOCK)return{drug,days,total_reports:drug?63:506,items:[{term:"Dizziness",count:11},{term:"Headache",count:7},{term:"Weakness",count:7},{term:"Nausea",count:5},{term:"Abdominal discomfort",count:4}]};
 const q=new URLSearchParams({days:String(days)});if(drug)q.set("drug",drug);return call(`/signals?${q}`);
}
export async function getAlerts(){return USE_MOCK?{items:[{drug:"Paracetamol",term:"Dizziness",count_24h:6,daily_average:0.3,ratio:21}]}:call("/alerts");}
