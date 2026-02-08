'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { getRunTrace, generateEvidence, replayRun } from '@/lib/api';

export default function RunTracePage() {
  const params = useParams();
  const runId = params.id as string;
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState<string | null>(null);

  useEffect(() => {
    if (runId) {
      getRunTrace(runId)
        .then(setData)
        .catch(() => {})
        .finally(() => setLoading(false));
    }
  }, [runId]);

  const handleEvidence = async () => {
    try {
      const res = await generateEvidence(runId);
      setMsg(`Evidence pack generated: ${res.evidence_pack_id}`);
    } catch (e: any) { setMsg(e.message); }
  };

  const handleReplay = async () => {
    try {
      const res = await replayRun(runId);
      setMsg(`Replay ${res.match ? 'matched' : 'DIVERGED'} - new run: ${res.replay_run_id}`);
    } catch (e: any) { setMsg(e.message); }
  };

  if (loading) return <div className="text-gray-500 p-8">Loading...</div>;
  if (!data) return <div className="text-red-500 p-8">Run not found</div>;

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Run Trace</div>
          <div className="header-subtitle font-mono text-xs">{runId}</div>
        </div>
        <div className="flex gap-2">
          <button className="button text-sm" onClick={handleEvidence}>Generate Evidence</button>
          <button className="button text-sm" onClick={handleReplay}>Replay</button>
        </div>
      </div>

      {msg && <div className="mt-4 p-3 bg-blue-50 border border-blue-200 rounded-lg text-sm">{msg}</div>}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-6">
        <div className="lg:col-span-2 card">
          <div className="card-header">Execution Trace</div>
          <div className="card-body">
            <div className="space-y-2">
              {data.trace?.map((event: any, i: number) => (
                <div key={i} className="flex items-start gap-3 p-3 bg-gray-50 rounded-lg">
                  <div className="w-2 h-2 bg-blue-500 rounded-full mt-1.5 flex-shrink-0"></div>
                  <div className="flex-1">
                    <div className="flex justify-between">
                      <span className="font-semibold text-sm">{event.step}</span>
                      <span className="text-xs text-gray-400">{event.timestamp?.slice(11, 23)}</span>
                    </div>
                    {event.details && Object.keys(event.details).length > 0 && (
                      <pre className="text-xs text-gray-600 mt-1">{JSON.stringify(event.details, null, 2)}</pre>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="space-y-4">
          {data.predictions && (
            <div className="card">
              <div className="card-header">Prediction</div>
              <div className="card-body">
                <pre className="text-sm font-mono">{JSON.stringify(data.predictions.prediction, null, 2)}</pre>
                <div className="text-xs text-gray-500 mt-2">
                  Model: {data.predictions.model_version_id}
                </div>
              </div>
            </div>
          )}

          {data.shap_summary?.top_features && (
            <div className="card">
              <div className="card-header">SHAP Explanation</div>
              <div className="card-body">
                <div className="space-y-1">
                  {data.shap_summary.top_features.slice(0, 8).map((f: any, i: number) => (
                    <div key={i} className="flex justify-between text-sm">
                      <span>{f.feature}</span>
                      <span className="font-mono">{f.mean_abs_shap.toFixed(4)}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {data.monitoring_snapshot && (
            <div className="card">
              <div className="card-header">Monitoring Snapshot</div>
              <div className="card-body text-sm">
                <div>Latency: {data.monitoring_snapshot.latency_ms?.toFixed(1)}ms</div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
