CREATE TABLE IF NOT EXISTS customers (
  customer_id TEXT PRIMARY KEY, name TEXT NOT NULL, do_not_call BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE TABLE IF NOT EXISTS technicians (
  technician_id TEXT PRIMARY KEY, name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS visits (
  service_date DATE NOT NULL, visit_id TEXT NOT NULL, customer_id TEXT NOT NULL REFERENCES customers,
  technician_id TEXT NOT NULL REFERENCES technicians, slot TIME NOT NULL, appliance TEXT NOT NULL,
  PRIMARY KEY(service_date,visit_id), UNIQUE(service_date,technician_id,slot)
);
CREATE TABLE IF NOT EXISTS waiting_list (
  service_date DATE NOT NULL, customer_id TEXT NOT NULL REFERENCES customers, preferred_slot TIME NOT NULL,
  appliance TEXT NOT NULL, PRIMARY KEY(service_date,customer_id)
);
CREATE TABLE IF NOT EXISTS call_responses (
  run_id UUID NOT NULL, service_date DATE NOT NULL, visit_id TEXT NOT NULL, raw_key TEXT,
  choice TEXT NOT NULL, decision TEXT NOT NULL, reason TEXT NOT NULL, human_handoff BOOLEAN NOT NULL,
  PRIMARY KEY(run_id,visit_id), FOREIGN KEY(service_date,visit_id) REFERENCES visits
);
CREATE TABLE IF NOT EXISTS final_schedule (
  service_date DATE NOT NULL, technician_id TEXT NOT NULL REFERENCES technicians, slot TIME NOT NULL,
  customer_id TEXT NOT NULL REFERENCES customers, visit_id TEXT NOT NULL, status TEXT NOT NULL
    CHECK (status IN ('confirmed','waitlist_reserved')), reason TEXT NOT NULL,
  PRIMARY KEY(service_date,technician_id,slot), UNIQUE(service_date,visit_id)
);
