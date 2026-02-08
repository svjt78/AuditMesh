'use client';

import { useEffect, useState } from 'react';
import { getPolicies } from '@/lib/api';

export default function PoliciesPage() {
  const [policies, setPolicies] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getPolicies()
      .then(setPolicies)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Policy Console</div>
          <div className="header-subtitle">Policy-as-code promotion gates</div>
        </div>
      </div>

      <div className="card mt-6">
        <div className="card-header">Promotion Policies</div>
        <div className="card-body">
          {loading && <p className="text-gray-500">Loading...</p>}
          {!loading && policies.length === 0 && <p className="text-gray-500">No policies configured.</p>}
          {policies.length > 0 && (
            <table className="table">
              <thead>
                <tr>
                  <th>Policy ID</th>
                  <th>Name</th>
                  <th>Gate Type</th>
                  <th>Condition</th>
                  <th>Threshold</th>
                  <th>Severity</th>
                  <th>Environment</th>
                </tr>
              </thead>
              <tbody>
                {policies.map((p) => (
                  <tr key={p.policy_id}>
                    <td className="font-mono text-xs">{p.policy_id}</td>
                    <td>{p.name}</td>
                    <td><span className="status-badge status-staging">{p.gate_type}</span></td>
                    <td className="font-mono text-xs">{p.condition}</td>
                    <td className="font-mono">{p.threshold}</td>
                    <td>
                      <span className={`status-badge ${p.severity === 'blocking' ? 'status-fail' : 'status-warn'}`}>
                        {p.severity}
                      </span>
                    </td>
                    <td>{p.environment}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
