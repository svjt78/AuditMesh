'use client';

import { useEffect, useState } from 'react';
import { apiFetch, getModels, getApprovals, getAlerts, runFullDemo } from '@/lib/api';

export default function DashboardPage() {
  const [health, setHealth] = useState<any>(null);
  const [stats, setStats] = useState({ models: 0, active: 0, pending: 0, alerts: 0 });
  const [error, setError] = useState<string | null>(null);
  const [demoRunning, setDemoRunning] = useState(false);
  const [demoResult, setDemoResult] = useState<any>(null);

  const loadStats = async () => {
    try {
      const h = await apiFetch<any>('/health');
      setHealth(h);

      const [models, approvals, alerts] = await Promise.all([
        getModels().catch(() => []),
        getApprovals().catch(() => []),
        getAlerts().catch(() => []),
      ]);

      setStats({
        models: models.length,
        active: models.filter((m: any) => m.status === 'active').length,
        pending: approvals.filter((a: any) => a.status === 'pending').length,
        alerts: alerts.filter((a: any) => a.status === 'open').length,
      });
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => { loadStats(); }, []);

  const handleRunDemo = async () => {
    setDemoRunning(true);
    setDemoResult(null);
    try {
      const result = await runFullDemo();
      setDemoResult(result);
      loadStats();
    } catch (e: any) { setError(e.message); }
    setDemoRunning(false);
  };

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">AuditMesh Dashboard</div>
          <div className="header-subtitle">
            MLOps, Model Monitoring & Governance Platform
          </div>
        </div>
        <div className="flex items-center gap-3">
          <button
            className="button primary"
            onClick={handleRunDemo}
            disabled={demoRunning}
          >
            {demoRunning ? 'Running Demo...' : 'Run Full Demo'}
          </button>
          {health && <span className="status-badge status-active">{health.status}</span>}
          {error && <span className="status-badge status-fail">error</span>}
        </div>
      </div>

      {demoResult && (
        <div className="mt-4 p-4 bg-green-50 border border-green-200 rounded-lg text-sm">
          <strong>Demo completed successfully!</strong>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2 mt-2">
            <div>Dataset: {demoResult.dataset?.dataset_version_id?.slice(0, 20)}</div>
            <div>Model AUC: {demoResult.model?.metrics?.auc_roc?.toFixed(4)}</div>
            <div>Cases Scored: {demoResult.scoring?.cases_scored}</div>
            <div>Alerts: {demoResult.monitoring?.alerts_fired}</div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mt-6">
        <div className="metric-card">
          <div className="metric-label">Models</div>
          <div className="metric-value">{stats.models}</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Active Deployments</div>
          <div className="metric-value">{stats.active}</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Pending Approvals</div>
          <div className="metric-value">{stats.pending}</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Active Alerts</div>
          <div className="metric-value">{stats.alerts}</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mt-6">
        <div className="card">
          <div className="card-header">Platform Capabilities</div>
          <div className="card-body">
            <div className="space-y-3">
              <div>
                <strong>MLOps</strong>
                <p className="text-sm text-gray-500">
                  Training pipelines, model registry, gated promotion, champion/challenger deployment
                </p>
              </div>
              <div>
                <strong>Monitoring</strong>
                <p className="text-sm text-gray-500">
                  Data quality, drift detection (PSI/KS), performance tracking, SLIs/SLOs, alerting
                </p>
              </div>
              <div>
                <strong>Governance</strong>
                <p className="text-sm text-gray-500">
                  Maker/checker approvals, policy-as-code, audit logs, evidence packs, replay
                </p>
              </div>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">Architecture</div>
          <div className="card-body">
            <div className="space-y-3">
              <div>
                <strong>Control Plane</strong>
                <p className="text-sm text-gray-500">
                  Registries, policies, approvals, audit logs
                </p>
              </div>
              <div>
                <strong>Data Plane</strong>
                <p className="text-sm text-gray-500">
                  Case intake, scoring, monitoring, evidence packs
                </p>
              </div>
              <div>
                <strong>Storage</strong>
                <p className="text-sm text-gray-500">
                  JSON/JSONL/CSV filesystem-backed, atomic writes, append-only logs
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
