'use client';

import { useEffect, useState } from 'react';
import { getMonitors } from '@/lib/api';

export default function MonitorsPage() {
  const [monitors, setMonitors] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getMonitors()
      .then(setMonitors)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Monitor Registry</div>
          <div className="header-subtitle">Configured monitoring rules and thresholds</div>
        </div>
      </div>

      <div className="card mt-6">
        <div className="card-header">Active Monitors</div>
        <div className="card-body">
          {loading && <p className="text-gray-500">Loading...</p>}
          {!loading && monitors.length === 0 && <p className="text-gray-500">No monitors configured.</p>}
          {monitors.length > 0 && (
            <table className="table">
              <thead>
                <tr>
                  <th>Monitor ID</th>
                  <th>Name</th>
                  <th>Metric</th>
                  <th>Operator</th>
                  <th>Threshold</th>
                  <th>Severity</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {monitors.map((m) => (
                  <tr key={m.monitor_id}>
                    <td className="font-mono text-xs">{m.monitor_id}</td>
                    <td>{m.name}</td>
                    <td className="font-mono">{m.metric}</td>
                    <td className="font-mono">{m.operator}</td>
                    <td className="font-mono">{m.threshold}</td>
                    <td>
                      <span className={`status-badge ${m.severity === 'critical' ? 'status-fail' : 'status-warn'}`}>
                        {m.severity}
                      </span>
                    </td>
                    <td>
                      <span className={`status-badge ${m.enabled ? 'status-active' : 'status-draft'}`}>
                        {m.enabled ? 'enabled' : 'disabled'}
                      </span>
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
