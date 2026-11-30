import Link from "next/link";

export default function Home() {
  return (
    <main className="wrap">
      <h1>Kundenportal-Demo</h1>
      <p className="muted">Nur lesend, nur synthetische Daten, nur lokal. Zwei fiktive Mandanten mit je eigener Datenbank.</p>
      <ul>
        <li><Link href="/login/demo-schreinerei">Als Schreinerei Musterholz (fiktiv) ansehen</Link></li>
        <li><Link href="/login/demo-pension">Als Pension Beispielhof (fiktiv) ansehen</Link></li>
      </ul>
    </main>
  );
}
