'use client';

import { useEffect, useState } from 'react';
import { getModels, requestPromotion, activateDeployment } from '@/lib/api';

export default function ModelsPage() {
  const [models, setModels] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    getModels()
      .then(setModels)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const handlePromote = async (id: string, stage: string) => {
    try {
      const res = await requestPromotion(id, { target_stage: stage, requester: 'user:console' });
      const failed = (res.gate_results || []).filter((g: any) => !g.passed).map((g: any) => g.gate_name);
      if (res.gates_passed) {
        setActionMsg('Promotion requested: all gates passed');
      } else {
        setActionMsg(`Promotion requested: failed gates: ${failed.join(', ') || 'unknown'}`);
      }
      load();
    } catch (e: any) { setActionMsg(e.message); }
  };

  const handleActivate = async (id: string) => {
    try {
      await activateDeployment({ model_version_id: id });
      setActionMsg('Model activated as champion');
      load();
    } catch (e: any) { setActionMsg(e.message); }
  };

  const statusClass = (s: string) => {
    const map: Record<string, string> = {
      draft: 'status-draft', staging_approved: 'status-staging',
      prod_approved: 'status-prod', active: 'status-active', retired: 'status-retired',
    };
    return `status-badge ${map[s] || 'status-draft'}`;
  };

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Model Registry</div>
          <div className="header-subtitle">Manage model versions and promotions</div>
        </div>
      </div>

      {actionMsg && <div className="mt-4 p-3 bg-blue-50 border border-blue-200 rounded-lg text-sm">{actionMsg}</div>}

      <div className="card mt-6">
        <div className="card-header">Registered Models</div>
        <div className="card-body">
          {loading && <p className="text-gray-500">Loading...</p>}
          {error && <p className="text-red-500">{error}</p>}
          {!loading && models.length === 0 && <p className="text-gray-500">No models registered. Run the demo to generate data.</p>}
          {models.length > 0 && (
            <table className="table">
              <thead>
                <tr>
                  <th>Version ID</th>
                  <th>Name</th>
                  <th>Type</th>
                  <th>Status</th>
                  <th>AUC</th>
                  <th>Created</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {models.map((m) => (
                  <tr key={m.model_version_id}>
                    <td className="font-mono text-xs">{m.model_version_id}</td>
                    <td>{m.name}</td>
                    <td>{m.model_type}</td>
                    <td><span className={statusClass(m.status)}>{m.status}</span></td>
                    <td>{m.metrics_summary?.auc_roc?.toFixed(4) || '-'}</td>
                    <td className="text-xs text-gray-500">{m.created_at?.slice(0, 19)}</td>
                    <td className="space-x-2">
                      {m.status === 'draft' && (
                        <button className="button text-xs" onClick={() => handlePromote(m.model_version_id, 'staging_approved')}>
                          Promote to Staging
                        </button>
                      )}
                      {m.status === 'staging_approved' && (
                        <button className="button text-xs" onClick={() => handlePromote(m.model_version_id, 'prod_approved')}>
                          Promote to Prod
                        </button>
                      )}
                      {m.status === 'prod_approved' && (
                        <button className="button primary text-xs" onClick={() => handleActivate(m.model_version_id)}>
                          Activate
                        </button>
                      )}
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
