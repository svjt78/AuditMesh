'use client';

import { useEffect, useState } from 'react';
import { getAlerts } from '@/lib/api';

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getAlerts()
      .then(setAlerts)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Alerts & Incidents</div>
          <div className="header-subtitle">Monitoring alerts and incident management</div>
        </div>
        <div className="text-sm">
          <span className="status-badge status-fail mr-2">{alerts.filter(a => a.severity === 'critical').length} critical</span>
          <span className="status-badge status-warn">{alerts.filter(a => a.severity === 'warning').length} warning</span>
        </div>
      </div>

      <div className="card mt-6">
        <div className="card-header">Active Alerts</div>
        <div className="card-body">
          {loading && <p className="text-gray-500">Loading...</p>}
          {!loading && alerts.length === 0 && <p className="text-gray-500">No alerts. System is healthy.</p>}
          {alerts.length > 0 && (
            <table className="table">
              <thead>
                <tr>
                  <th>Alert ID</th>
                  <th>Monitor</th>
                  <th>Severity</th>
                  <th>Metric</th>
                  <th>Value</th>
                  <th>Threshold</th>
                  <th>Message</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {alerts.map((a) => (
                  <tr key={a.alert_id}>
                    <td className="font-mono text-xs">{a.alert_id}</td>
                    <td className="text-xs">{a.monitor_id}</td>
                    <td>
                      <span className={`status-badge ${a.severity === 'critical' ? 'status-fail' : a.severity === 'warning' ? 'status-warn' : 'status-pass'}`}>
                        {a.severity}
                      </span>
                    </td>
                    <td className="font-mono text-sm">{a.metric}</td>
                    <td className="font-mono">{a.value?.toFixed(4)}</td>
                    <td className="font-mono">{a.threshold}</td>
                    <td className="text-xs">{a.message}</td>
                    <td className="text-xs text-gray-500">{a.created_at?.slice(0, 19)}</td>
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
