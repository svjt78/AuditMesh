'use client';

import { useEffect, useState } from 'react';
import { getModels, getModel } from '@/lib/api';

export default function ExperimentsPage() {
  const [models, setModels] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getModels()
      .then(setModels)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const viewDetail = async (id: string) => {
    try {
      const detail = await getModel(id);
      setSelected(detail);
    } catch {}
  };

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Experiment Tracker</div>
          <div className="header-subtitle">Compare training runs and metrics</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-6">
        <div className="card">
          <div className="card-header">Training Runs</div>
          <div className="card-body">
            {loading && <p className="text-gray-500">Loading...</p>}
            {models.length === 0 && !loading && <p className="text-gray-500">No experiments yet.</p>}
            <div className="space-y-2">
              {models.map((m) => (
                <div
                  key={m.model_version_id}
                  className="p-3 border rounded-lg cursor-pointer hover:bg-gray-50 transition"
                  onClick={() => viewDetail(m.model_version_id)}
                >
                  <div className="flex justify-between items-center">
                    <div>
                      <div className="font-semibold text-sm">{m.name} v{m.version}</div>
                      <div className="text-xs text-gray-500">{m.model_type} | {m.dataset_version_id}</div>
                    </div>
                    <div className="text-right">
                      <div className="font-mono text-sm">AUC: {m.metrics_summary?.auc_roc?.toFixed(4) || '-'}</div>
                      <div className={`status-badge ${m.status === 'active' ? 'status-active' : 'status-draft'}`}>{m.status}</div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">Experiment Details</div>
          <div className="card-body">
            {!selected && <p className="text-gray-500">Select an experiment to view details</p>}
            {selected && (
              <div className="space-y-4">
                <div>
                  <h3 className="font-semibold">Metrics</h3>
                  <div className="grid grid-cols-2 gap-2 mt-2">
                    {selected.metrics && Object.entries(selected.metrics.metrics || {}).map(([k, v]: [string, any]) => (
                      <div key={k} className="p-2 bg-gray-50 rounded text-sm">
                        <span className="text-gray-500">{k}:</span>{' '}
                        <span className="font-mono">{v !== null ? Number(v).toFixed(4) : '-'}</span>
                      </div>
                    ))}
                  </div>
                </div>
                {selected.shap_summary?.top_features && (
                  <div>
                    <h3 className="font-semibold">Top SHAP Features</h3>
                    <div className="space-y-1 mt-2">
                      {selected.shap_summary.top_features.slice(0, 8).map((f: any, i: number) => (
                        <div key={i} className="flex justify-between text-sm">
                          <span>{f.feature}</span>
                          <span className="font-mono">{f.mean_abs_shap.toFixed(4)}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                {selected.signature && (
                  <div>
                    <h3 className="font-semibold">Signature</h3>
                    <div className="text-xs text-gray-500 mt-1">
                      <div>Model: {selected.signature.model_class}</div>
                      <div>sklearn: {selected.signature.sklearn_version}</div>
                      <div>Features: {selected.signature.input_features?.length}</div>
                      <div className="font-mono mt-1">Hash: {selected.signature.model_hash?.slice(0, 16)}...</div>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
