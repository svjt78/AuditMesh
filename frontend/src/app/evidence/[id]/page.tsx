'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { getEvidence, generateEvidence, replayRun } from '@/lib/api';

export default function EvidenceDetailPage() {
  const params = useParams();
  const runId = params.id as string;
  const [pack, setPack] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    getEvidence(runId)
      .then(setPack)
      .catch(() => setPack(null))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, [runId]);

  const handleGenerate = async () => {
    try {
      const res = await generateEvidence(runId);
      setPack(res);
      setMsg('Evidence pack generated');
    } catch (e: any) { setMsg(e.message); }
  };

  const handleReplay = async () => {
    try {
      const res = await replayRun(runId);
      setMsg(`Replay ${res.match ? 'MATCHED' : 'DIVERGED'} - replay run: ${res.replay_run_id}`);
    } catch (e: any) { setMsg(e.message); }
  };

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Evidence Pack</div>
          <div className="header-subtitle font-mono text-xs">{runId}</div>
        </div>
        <div className="flex gap-2">
          {!pack && <button className="button primary text-sm" onClick={handleGenerate}>Generate Evidence</button>}
          {pack && <button className="button text-sm" onClick={handleReplay}>Replay Decision</button>}
        </div>
      </div>

      {msg && <div className="mt-4 p-3 bg-blue-50 border border-blue-200 rounded-lg text-sm">{msg}</div>}

      {loading && <p className="text-gray-500 mt-6">Loading...</p>}

      {!loading && !pack && (
        <div className="card mt-6">
          <div className="card-body text-center py-12">
            <p className="text-gray-500 mb-4">No evidence pack exists for this run yet.</p>
            <button className="button primary" onClick={handleGenerate}>Generate Evidence Pack</button>
          </div>
        </div>
      )}

      {pack && (
        <div className="space-y-4 mt-6">
          {/* Integrity */}
          <div className="card">
            <div className="card-header">Integrity</div>
            <div className="card-body">
              <div className="font-mono text-xs">
                <div>Pack Hash: {pack.integrity?.pack_hash}</div>
                <div className="mt-1">Generated: {pack.generated_at}</div>
              </div>
            </div>
          </div>

          {/* Predictions */}
          {pack.sections?.predictions && (
            <div className="card">
              <div className="card-header">Predictions</div>
              <div className="card-body">
                <pre className="text-sm font-mono bg-gray-50 p-3 rounded">
                  {JSON.stringify(pack.sections.predictions.prediction, null, 2)}
                </pre>
              </div>
            </div>
          )}

          {/* Model Info */}
          {pack.sections?.model_info && (
            <div className="card">
              <div className="card-header">Model Info</div>
              <div className="card-body text-sm space-y-1">
                <div>Version: {pack.sections.model_info.model_version_id}</div>
                <div>Name: {pack.sections.model_info.name}</div>
                <div>Type: {pack.sections.model_info.model_type}</div>
                <div className="font-mono text-xs">Hash: {pack.sections.model_info.content_hash}</div>
              </div>
            </div>
          )}

          {/* SHAP */}
          {pack.sections?.shap_explanation?.top_features && (
            <div className="card">
              <div className="card-header">SHAP Explanation</div>
              <div className="card-body">
                <div className="space-y-1">
                  {pack.sections.shap_explanation.top_features.slice(0, 8).map((f: any, i: number) => (
                    <div key={i} className="flex justify-between text-sm">
                      <span>{f.feature}</span>
                      <span className="font-mono">{f.mean_abs_shap.toFixed(4)}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Approval Records */}
          {pack.sections?.approval_records?.length > 0 && (
            <div className="card">
              <div className="card-header">Approval Records</div>
              <div className="card-body">
                {pack.sections.approval_records.map((a: any, i: number) => (
                  <div key={i} className="p-2 bg-gray-50 rounded mb-2 text-sm">
                    <div className="flex justify-between">
                      <span>{a.approval_id}</span>
                      <span className={`status-badge status-${a.status}`}>{a.status}</span>
                    </div>
                    <div className="text-xs text-gray-500">{a.target_stage} | {a.requester}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Audit Trail */}
          {pack.sections?.audit_trail?.length > 0 && (
            <div className="card">
              <div className="card-header">Audit Trail</div>
              <div className="card-body">
                {pack.sections.audit_trail.map((e: any, i: number) => (
                  <div key={i} className="p-2 bg-gray-50 rounded mb-1 text-xs font-mono">
                    {e.timestamp?.slice(0, 19)} | {e.action} | {e.actor}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
