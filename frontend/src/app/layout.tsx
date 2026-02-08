import type { Metadata } from 'next';
import '../styles/globals.css';

export const metadata: Metadata = {
  title: 'AuditMesh',
  description: 'MLOps, Model Monitoring & Governance Platform',
};

const controlPlaneNav = [
  { href: '/models', label: 'Model Registry' },
  { href: '/experiments', label: 'Experiments' },
  { href: '/datasets', label: 'Datasets' },
  { href: '/policies', label: 'Policies' },
  { href: '/monitors', label: 'Monitors' },
  { href: '/drift', label: 'Drift Setup' },
  { href: '/approvals', label: 'Approvals' },
  { href: '/audit', label: 'Audit Viewer' },
];

const dataPlaneNav = [
  { href: '/cases', label: 'Case Intake' },
  { href: '/dashboards', label: 'Dashboards' },
  { href: '/alerts', label: 'Alerts' },
  { href: '/evidence', label: 'Evidence Packs' },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="app-shell">
          <aside className="app-sidebar">
            <div className="brand">
              <div className="brand-mark">AM</div>
              <div>
                <div className="brand-title">AuditMesh</div>
                <div className="brand-subtitle">MLOps & Governance</div>
              </div>
            </div>

            <a href="/" className="nav-link">Dashboard</a>

            <div className="nav-section">
              <div className="nav-section-label">Control Plane</div>
              {controlPlaneNav.map((item) => (
                <a key={item.href} href={item.href} className="nav-link">
                  {item.label}
                </a>
              ))}
            </div>

            <div className="nav-section">
              <div className="nav-section-label">Data Plane</div>
              {dataPlaneNav.map((item) => (
                <a key={item.href} href={item.href} className="nav-link">
                  {item.label}
                </a>
              ))}
            </div>

            <div className="sidebar-footer">
              <div className="pill">Filesystem-backed</div>
              <div className="pill">Append-only audit</div>
            </div>
          </aside>
          <main className="app-main">
            <div className="app-content">{children}</div>
          </main>
        </div>
      </body>
    </html>
  );
}
