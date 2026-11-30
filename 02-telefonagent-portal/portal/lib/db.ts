// Data access layer. The tenant comes ONLY from the session cookie, never from the URL.
// Each tenant has its own database file, so a query can never reach another tenant's rows.
import { DatabaseSync } from "node:sqlite";
import { existsSync } from "node:fs";
import { join } from "node:path";

const TENANT_RE = /^demo-[a-z]+$/;

export type Call = { id: number; started_at: string; channel: string; intent: string; action: string; outcome: string; duration_s: number; ref: string | null };
export type Callback = { ref: string; created_at: string; phone_masked: string; number_confirmed: number; reason: string; status: string; handoff: number };
export type Faq = { id: number; question: string; answer: string; version: number };
export type Tenant = { id: string; name: string; hours: string };

export function openTenantDb(sessionTenant: string | undefined): DatabaseSync {
  if (!sessionTenant || !TENANT_RE.test(sessionTenant)) throw new Error("no valid session tenant");
  const file = join(process.cwd(), "data", "tenants", `${sessionTenant}.db`);
  if (!existsSync(file)) throw new Error("unknown tenant");
  return new DatabaseSync(file, { readOnly: true });
}

export function loadPortal(sessionTenant: string | undefined) {
  const db = openTenantDb(sessionTenant);
  try {
    const tenant = db.prepare("SELECT id, name, hours FROM tenant").get() as Tenant;
    const calls = db.prepare("SELECT * FROM calls ORDER BY started_at DESC").all() as Call[];
    const callbacks = db.prepare("SELECT * FROM callbacks ORDER BY created_at DESC").all() as Callback[];
    // only approved knowledge is ever shown (drafts stay invisible)
    const faq = db.prepare("SELECT id, question, answer, version FROM faq WHERE approved = 1").all() as Faq[];
    return { tenant, calls, callbacks, faq };
  } finally {
    db.close();
  }
}
