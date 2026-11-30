import { cookies } from "next/headers";
import { loadPortal } from "@/lib/db";

export const dynamic = "force-dynamic";

export default async function Portal({ params }: { params: Promise<{ tenant: string }> }) {
  const { tenant } = await params;
  const session = (await cookies()).get("demo_tenant")?.value;
  if (session !== tenant) {
    return (
      <main className="wrap">
        <h1>403: kein Zugriff</h1>
        <p className="muted">Diese Sitzung gehört zu einem anderen Mandanten. Daten werden nur aus der eigenen Datenbank gelesen.</p>
      </main>
    );
  }
  const { tenant: t, calls, callbacks, faq } = loadPortal(session);
  const open = callbacks.filter((c) => c.status === "offen").length;
  const refused = calls.filter((c) => c.action === "none").length;
  const label: Record<string, string> = { faq: "FAQ", callback: "Rückruf", appointment: "Terminwunsch", lead: "Anfrage", none: "abgelehnt" };
  return (
    <main className="wrap">
      <header className="top">
        <div>
          <h1>{t.name}</h1>
          <p className="muted">Kundenportal · nur lesend · synthetische Daten</p>
        </div>
      </header>
      <section className="kpis">
        <div className="kpi"><b>{calls.length}</b><span>Gespräche</span></div>
        <div className="kpi"><b>{open}</b><span>offene Rückrufe</span></div>
        <div className="kpi"><b>{refused}</b><span>abgelehnte Aktionen</span></div>
      </section>
      <h2>Rückrufe</h2>
      <div className="scroll">
        <table>
          <thead><tr><th>Vorgang</th><th>Anliegen</th><th>Nummer</th><th>Status</th></tr></thead>
          <tbody>
            {callbacks.map((c) => (
              <tr key={c.ref}>
                <td className="mono">{c.ref}</td>
                <td>{c.reason}{c.handoff ? <span className="tag warn">Übergabe an Mensch</span> : null}</td>
                <td className="mono">{c.phone_masked}{c.number_confirmed ? null : <span className="tag bad">Nummer unbestätigt</span>}</td>
                <td>{c.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2>Letzte Gespräche</h2>
      <div className="scroll">
        <table>
          <thead><tr><th>Zeit</th><th>Kanal</th><th>Anliegen</th><th>Aktion</th><th>Ergebnis</th></tr></thead>
          <tbody>
            {calls.slice(0, 12).map((c) => (
              <tr key={c.id}>
                <td className="mono">{c.started_at.replace("T", " ")}</td>
                <td>{c.channel}</td>
                <td>{c.intent}</td>
                <td>{label[c.action] ?? c.action}</td>
                <td className={c.action === "none" ? "badtext" : ""}>{c.outcome}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2>Öffnungszeiten & FAQ (nur freigegeben)</h2>
      <ul className="faq">
        {faq.map((f) => (
          <li key={f.id}><b>{f.question}</b><br />{f.answer} <span className="muted">· Version {f.version}</span></li>
        ))}
      </ul>
    </main>
  );
}
