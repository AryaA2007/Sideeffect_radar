import React from "react";
export default function AlertsPanel({items}){return items.length?<div className="alerts-list">{items.map((a,i)=><article className="alert-item" key={i}><strong>{a.drug} Â· {a.term}</strong><p>{a.count_24h} reports in 24 h Â· usually {a.daily_average} a day</p></article>)}</div>:<p className="empty">No alerts right now.</p>;}
