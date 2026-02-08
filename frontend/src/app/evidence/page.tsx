'use client';

import { useEffect, useState } from 'react';
import { getRuns } from '@/lib/api';

export default function EvidenceListPage() {
  const [runs, setRuns] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getRuns()
      .then(setRuns)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Evidence Packs</div>
          <div className="header-subtitle">Generate and view regulator-ready evidence</div>
        </div>
      </div>

      <div className="card mt-6">
        <div className="card-header">Runs Available for Evidence</div>
        <div className="card-body">
          {loading && <p className="text-gray-500">Loading...</p>}
          {!loading && runs.length === 0 && <p className="text-gray-500">No runs available. Score some cases first.</p>}
          {runs.length > 0 && (
            <table className="table">
              <thead>
                <tr>
                  <th>Run ID</th>
                  <th>Case ID</th>
                  <th>Model</th>
                  <th>Predicted At</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((r) => (
                  <tr key={r.run_id}>
                    <td className="font-mono text-xs">{r.run_id}</td>
                    <td className="text-xs">{r.case_id || '-'}</td>
                    <td className="font-mono text-xs">{r.model_version_id || '-'}</td>
                    <td className="text-xs text-gray-500">{r.predicted_at?.slice(0, 19) || '-'}</td>
                    <td>
                      <a href={`/evidence/${r.run_id}`} className="button text-xs">View / Generate</a>
                    </td>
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
