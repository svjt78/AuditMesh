'use client';

import { useEffect, useState } from 'react';
import {
  getModels,
  getContracts,
  getBaselines,
  createContract,
  computeBaseline,
} from '@/lib/api';

export default function DriftSetupPage() {
  const [models, setModels] = useState<any[]>([]);
  const [contracts, setContracts] = useState<any[]>([]);
  const [baselines, setBaselines] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState<string | null>(null);

  const [selectedModel, setSelectedModel] = useState<string>('');
  const [selectedContract, setSelectedContract] = useState<string>('');
  const [sourceType, setSourceType] = useState<'training' | 'production'>('training');
  const [windowType, setWindowType] = useState<'count' | 'time'>('count');
  const [windowSize, setWindowSize] = useState<number>(50);
  const [initLoading, setInitLoading] = useState(false);

  const load = () => {
    setLoading(true);
    Promise.all([getModels(), getContracts(), getBaselines()])
      .then(([m, c, b]) => {
        setModels(m);
        setContracts(c);
        setBaselines(b);
        if (!selectedModel && m?.length) setSelectedModel(m[0].model_version_id);
        if (!selectedContract && c?.length) setSelectedContract(c[0].contract_id);
      })
      .catch((e) => setMsg(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const handleCreateContract = async () => {
    if (!selectedModel) return;
    try {
      const res = await createContract({ model_version_id: selectedModel, drift_policies: {} });
      setMsg(`Contract created: ${res.contract_id}`);
      load();
    } catch (e: any) {
      setMsg(e.message);
    }
  };

  const handleComputeBaseline = async () => {
    if (!selectedContract) return;
    try {
      const body: any = { source_type: sourceType };
      if (sourceType === 'production') {
        body.window_config = { window_type: windowType, window_size: windowSize };
      }
      const res = await computeBaseline(selectedContract, body);
      setMsg(`Baseline computed: ${res.baseline_id}`);
      load();
    } catch (e: any) {
      setMsg(e.message);
    }
  };

  const handleInitialize = async () => {
    if (!selectedModel) return;
    setInitLoading(true);
    try {
      let contractId = selectedContract;
      const existing = contracts.find((c) => c.model_version_id === selectedModel);
      if (existing) {
        contractId = existing.contract_id;
        setSelectedContract(existing.contract_id);
      } else {
        const created = await createContract({ model_version_id: selectedModel, drift_policies: {} });
        contractId = created.contract_id;
        setSelectedContract(contractId);
      }

      const body: any = { source_type: sourceType };
      if (sourceType === 'production') {
        body.window_config = { window_type: windowType, window_size: windowSize };
      }
      const baseline = await computeBaseline(contractId, body);
      setMsg(`Initialized drift monitoring: ${contractId}, baseline ${baseline.baseline_id}`);
      load();
    } catch (e: any) {
      setMsg(e.message);
    } finally {
      setInitLoading(false);
    }
  };

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Drift Monitoring Setup</div>
          <div className="header-subtitle">Create contracts and baselines for drift monitoring</div>
        </div>
      </div>

      {msg && <div className="mt-4 p-3 bg-blue-50 border border-blue-200 rounded-lg text-sm">{msg}</div>}

      <div className="card mt-6">
        <div className="card-header">Quick Init</div>
        <div className="card-body">
          <div className="text-sm text-gray-500 mb-3">Create contract and baseline in one action using the current settings below.</div>
          <div className="flex items-center gap-3">
            <button className="button primary" onClick={handleInitialize} disabled={initLoading || !selectedModel}>
              {initLoading ? 'Initializing...' : 'Initialize Drift Monitoring'}
            </button>
          </div>
        </div>
      </div>

      <div className="card mt-6">
        <div className="card-header">Create Contract</div>
        <div className="card-body">
          {loading && <p className="text-gray-500">Loading...</p>}
          {!loading && models.length === 0 && <p className="text-gray-500">No models found.</p>}
          {models.length > 0 && (
            <div className="flex items-center gap-3">
              <select
                className="input"
                value={selectedModel}
                onChange={(e) => setSelectedModel(e.target.value)}
              >
                {models.map((m) => (
                  <option key={m.model_version_id} value={m.model_version_id}>
                    {m.model_version_id} {m.status === 'active' ? '(active)' : ''}
                  </option>
                ))}
              </select>
              <button className="button primary" onClick={handleCreateContract}>Create Contract</button>
            </div>
          )}
        </div>
      </div>

      <div className="card mt-6">
        <div className="card-header">Compute Baseline</div>
        <div className="card-body">
          {contracts.length === 0 && <p className="text-gray-500">Create a contract first.</p>}
          {contracts.length > 0 && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="text-xs text-gray-500">Contract</label>
                <select
                  className="input w-full mt-1"
                  value={selectedContract}
                  onChange={(e) => setSelectedContract(e.target.value)}
                >
                  {contracts.map((c) => (
                    <option key={c.contract_id} value={c.contract_id}>
                      {c.contract_id} ({c.model_version_id})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-xs text-gray-500">Source</label>
                <select
                  className="input w-full mt-1"
                  value={sourceType}
                  onChange={(e) => setSourceType(e.target.value as 'training' | 'production')}
                >
                  <option value="training">Training Data</option>
                  <option value="production">Production Window</option>
                </select>
              </div>

              {sourceType === 'production' && (
                <>
                  <div>
                    <label className="text-xs text-gray-500">Window Type</label>
                    <select
                      className="input w-full mt-1"
                      value={windowType}
                      onChange={(e) => setWindowType(e.target.value as 'count' | 'time')}
                    >
                      <option value="count">Count Window</option>
                      <option value="time">Time Window (min)</option>
                    </select>
                  </div>
                  <div>
                    <label className="text-xs text-gray-500">Window Size</label>
                    <input
                      className="input w-full mt-1"
                      type="number"
                      min={1}
                      value={windowSize}
                      onChange={(e) => setWindowSize(Number(e.target.value))}
                    />
                  </div>
                </>
              )}
            </div>
          )}

          {contracts.length > 0 && (
            <div className="mt-4">
              <button className="button primary" onClick={handleComputeBaseline}>Compute Baseline</button>
            </div>
          )}
        </div>
      </div>

      <div className="card mt-6">
        <div className="card-header">Contracts</div>
        <div className="card-body">
          {contracts.length === 0 && <p className="text-gray-500">No contracts found.</p>}
          {contracts.length > 0 && (
            <table className="table">
              <thead>
                <tr>
                  <th>Contract ID</th>
                  <th>Model</th>
                  <th>Created</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {contracts.map((c) => (
                  <tr key={c.contract_id}>
                    <td className="font-mono text-xs">{c.contract_id}</td>
                    <td className="font-mono text-xs">{c.model_version_id}</td>
                    <td className="text-xs text-gray-500">{c.created_at?.slice(0, 19)}</td>
                    <td>{c.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      <div className="card mt-6">
        <div className="card-header">Baselines</div>
        <div className="card-body">
          {baselines.length === 0 && <p className="text-gray-500">No baselines computed.</p>}
          {baselines.length > 0 && (
            <table className="table">
              <thead>
                <tr>
                  <th>Baseline ID</th>
                  <th>Contract</th>
                  <th>Source</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {baselines.map((b) => (
                  <tr key={b.baseline_id}>
                    <td className="font-mono text-xs">{b.baseline_id}</td>
                    <td className="font-mono text-xs">{b.contract_id}</td>
                    <td>{b.source_type}</td>
                    <td className="text-xs text-gray-500">{b.created_at?.slice(0, 19)}</td>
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
