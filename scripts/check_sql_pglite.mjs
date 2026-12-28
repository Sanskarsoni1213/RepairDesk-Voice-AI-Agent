// Optional local PostgreSQL-engine schema/constraint check (WASM, not a server).
// Install in the project: npm install --no-save @electric-sql/pglite
import { PGlite } from "@electric-sql/pglite";
import fs from "node:fs/promises";
const r=JSON.parse(await fs.readFile("artifacts/run.json","utf8"));
const db=new PGlite();
const day=r.service_date;
await db.exec(await fs.readFile("schema.sql","utf8"));
for(const t of r.technicians) await db.query("INSERT INTO technicians VALUES ($1,$2)",[t.technician_id,t.name]);
for(const v of r.visits){
  await db.query("INSERT INTO customers(customer_id,name) VALUES ($1,$2)",[v.customer_id,v.customer_name]);
  await db.query("INSERT INTO visits VALUES ($1,$2,$3,$4,$5,$6)",[day,v.visit_id,v.customer_id,v.technician_id,v.slot,v.appliance]);
}
for(const w of r.waiting_list){
  await db.query("INSERT INTO customers(customer_id,name) VALUES ($1,$2)",[w.customer_id,w.customer_name]);
  await db.query("INSERT INTO waiting_list VALUES ($1,$2,$3,$4)",[day,w.customer_id,w.slot,w.appliance]);
}
for(const s of r.results){
  await db.query("INSERT INTO call_responses VALUES ($1,$2,$3,$4,$5,$6,$7,$8)",[r.run_id,day,s.visit.visit_id,s.call.choice,s.call_choice,s.outcome.decision,s.outcome.reason,s.outcome.human_handoff]);
  if(s.outcome.opted_out) await db.query("UPDATE customers SET do_not_call=true WHERE customer_id=$1",[s.visit.customer_id]);
}
for(const x of r.schedule) await db.query("INSERT INTO final_schedule VALUES ($1,$2,$3,$4,$5,$6,$7)",[day,x.technician_id,x.slot,x.customer_id,x.visit_id,x.status,x.reason]);
const schedule=(await db.query("SELECT technician_id,slot,customer_id,visit_id,status,reason FROM final_schedule WHERE service_date=$1 ORDER BY technician_id,slot",[day])).rows;
let duplicateRejected=false;let sqlstate=null;
try {const x=r.schedule[0];await db.query("INSERT INTO final_schedule VALUES ($1,$2,$3,$4,$5,$6,$7)",[day,x.technician_id,x.slot,x.customer_id,"duplicate","confirmed","constraint test"]);}
catch(e){duplicateRejected=true;sqlstate=e.code;}
const version=(await db.query("SELECT version()")).rows[0].version;
const calls=(await db.query("SELECT count(*)::integer AS count FROM call_responses")).rows[0].count;
const optedOut=(await db.query("SELECT customer_id FROM customers WHERE do_not_call=true")).rows;
if(!duplicateRejected||schedule.length!==r.schedule.length||calls!==10) throw Error("SQL verification failed");
const evidence={engine:"PGlite (actual PostgreSQL WASM engine, not network server)",version,service_date:day,calls_logged:calls,schedule,duplicateRejected,sqlstate,optedOut};
await fs.writeFile("artifacts/postgres_engine_evidence.json",JSON.stringify(evidence,null,2));
console.log(JSON.stringify(evidence,null,2));
await db.close();
