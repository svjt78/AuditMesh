'use client';

import { useEffect, useState } from 'react';
import { getDatasets, generateDataset, getModels } from '@/lib/api';

export default function DatasetsPage() {
  const [datasets, setDatasets] = useState<any[]>([]);
  const [modelsByDataset, setModelsByDataset] = useState<Record<string, any[]>>({});
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    Promise.all([getDatasets(), getModels()])
      .then(([ds, models]) => {
        setDatasets(ds);
        const grouped: Record<string, any[]> = {};
        for (const m of models || []) {
          const key = m.dataset_version_id;
          if (!key) continue;
          if (!grouped[key]) grouped[key] = [];
          grouped[key].push(m);
        }
        setModelsByDataset(grouped);
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const res = await generateDataset({ name: 'insurance_fraud', n_train: 5000, n_eval: 1000 });
      setMsg(`Generated dataset: ${res.dataset_version_id} (${res.record_count} records)`);
      load();
    } catch (e: any) { setMsg(e.message); }
    setGenerating(false);
  };

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Dataset Registry</div>
          <div className="header-subtitle">Manage versioned datasets</div>
        </div>
        <button className="button primary" onClick={handleGenerate} disabled={generating}>
          {generating ? 'Generating...' : 'Generate Dataset'}
        </button>
      </div>

      {msg && <div className="mt-4 p-3 bg-green-50 border border-green-200 rounded-lg text-sm">{msg}</div>}

      <div className="card mt-6">
        <div className="card-header">Registered Datasets</div>
        <div className="card-body">
          {loading && <p className="text-gray-500">Loading...</p>}
          {!loading && datasets.length === 0 && <p className="text-gray-500">No datasets yet. Click Generate Dataset to create one.</p>}
          {datasets.length > 0 && (
            <table className="table">
              <thead>
                <tr>
                  <th>Version ID</th>
                  <th>Name</th>
                  <th>Records</th>
                  <th>Eval</th>
                  <th>Features</th>
                  <th>Target</th>
                  <th>Models</th>
                  <th>Status</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {datasets.map((d) => (
                  (() => {
                    const models = modelsByDataset[d.dataset_version_id] || [];
                    const modelLabels = models.map((m) => m.model_version_id);
                    return (
                  <tr key={d.dataset_version_id}>
                    <td className="font-mono text-xs">{d.dataset_version_id}</td>
                    <td>{d.name}</td>
                    <td>{d.record_count?.toLocaleString()}</td>
                    <td>{d.eval_count?.toLocaleString()}</td>
                    <td>{d.feature_count}</td>
                    <td className="font-mono text-xs">{d.target_column}</td>
                    <td className="text-xs">
                      {modelLabels.length === 0 && <span className="text-gray-400">—</span>}
                      {modelLabels.length > 0 && (
                        <div className="space-y-1">
                          {modelLabels.slice(0, 3).map((id: string) => (
                            <div key={id} className="font-mono text-[11px]">{id}</div>
                          ))}
                          {modelLabels.length > 3 && (
                            <div className="text-[11px] text-gray-500">+{modelLabels.length - 3} more</div>
                          )}
                        </div>
                      )}
                    </td>
                    <td><span className="status-badge status-active">{d.status}</span></td>
                    <td className="text-xs text-gray-500">{d.created_at?.slice(0, 19)}</td>
                  </tr>
                    );
                  })()
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
