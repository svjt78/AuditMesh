'use client';

import { Fragment, useEffect, useState } from 'react';
import {
  getSLIs,
  getDriftReports,
  getPerformanceReports,
  runMonitoringCheck,
  runWindowedCheck,
  getRetrainingRecommendations,
} from '@/lib/api';

export default function DashboardsPage() {
  const [slis, setSlis] = useState<any>(null);
  const [drift, setDrift] = useState<any[]>([]);
  const [perf, setPerf] = useState<any[]>([]);
  const [retraining, setRetraining] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState<string | null>(null);
  const [windowType, setWindowType] = useState<'count' | 'time'>('count');
  const [windowSize, setWindowSize] = useState<number>(50);
  const [expandedReport, setExpandedReport] = useState<string | null>(null);

  const renderHistogram = (counts: number[], maxBars = 16) => {
    if (!counts || counts.length === 0) return null;
    const max = Math.max(...counts, 1);
    const trimmed = counts.slice(0, maxBars);
    return (
      <div className="histogram">
        {trimmed.map((c, i) => (
          <div
            key={`${i}-${c}`}
            className="histogram-bar"
            style={{ height: `${Math.round((c / max) * 100)}%` }}
            title={`${c}`}
          />
        ))}
      </div>
    );
  };
  const load = () => {
    setLoading(true);
    Promise.all([getSLIs(), getDriftReports(), getPerformanceReports(), getRetrainingRecommendations()])
      .then(([s, d, p, r]) => { setSlis(s); setDrift(d); setPerf(p); setRetraining(r); })
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const handleCheck = async () => {
    try {
      const res = windowType && windowSize
        ? await runWindowedCheck({ window_type: windowType, window_size: windowSize })
        : await runMonitoringCheck();
      setMsg(`Monitoring check complete: ${res.runs_analyzed} runs analyzed, ${res.alerts?.length || 0} alerts fired`);
      load();
    } catch (e: any) { setMsg(e.message); }
  };

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Monitoring Dashboards</div>
          <div className="header-subtitle">Drift, performance, and operational metrics</div>
        </div>
        <div className="flex items-center gap-2">
          <select
            className="input"
            value={windowType}
            onChange={(e) => setWindowType(e.target.value as 'count' | 'time')}
          >
            <option value="count">Count Window</option>
            <option value="time">Time Window (min)</option>
          </select>
          <input
            className="input w-24"
            type="number"
            value={windowSize}
            min={1}
            onChange={(e) => setWindowSize(Number(e.target.value))}
          />
          <button className="button primary" onClick={handleCheck}>Run Monitoring Check</button>
        </div>
      </div>

      {msg && <div className="mt-4 p-3 bg-blue-50 border border-blue-200 rounded-lg text-sm">{msg}</div>}

      {/* SLI Cards */}
      {slis?.slis && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
          <div className="metric-card">
            <div className="metric-label">Latency P50</div>
            <div className="metric-value">{slis.slis.latency_p50_ms?.toFixed(0) || 0}ms</div>
          </div>
          <div className="metric-card">
            <div className="metric-label">Latency P99</div>
            <div className="metric-value">{slis.slis.latency_p99_ms?.toFixed(0) || 0}ms</div>
          </div>
          <div className="metric-card">
            <div className="metric-label">Error Rate</div>
            <div className="metric-value">{((slis.slis.error_rate || 0) * 100).toFixed(2)}%</div>
          </div>
          <div className="metric-card">
            <div className="metric-label">Total Runs</div>
            <div className="metric-value">{slis.slis.total_runs || 0}</div>
          </div>
        </div>
      )}

      {/* SLO Compliance */}
      {slis?.slos && (
        <div className="card mt-6">
          <div className="card-header">SLO Compliance</div>
          <div className="card-body">
            <div className="grid grid-cols-2 gap-4">
              <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
                <div>
                  <div className="font-semibold text-sm">Latency P99</div>
                  <div className="text-xs text-gray-500">Target: &lt; {slis.slos.latency_p99_slo}ms</div>
                </div>
                <span className={`status-badge ${slis.slos.latency_p99_compliant ? 'status-pass' : 'status-fail'}`}>
                  {slis.slos.latency_p99_compliant ? 'Compliant' : 'Breached'}
                </span>
              </div>
              <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
                <div>
                  <div className="font-semibold text-sm">Error Rate</div>
                  <div className="text-xs text-gray-500">Target: &lt; {(slis.slos.error_rate_slo * 100).toFixed(1)}%</div>
                </div>
                <span className={`status-badge ${slis.slos.error_rate_compliant ? 'status-pass' : 'status-fail'}`}>
                  {slis.slos.error_rate_compliant ? 'Compliant' : 'Breached'}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Drift Reports */}
      <div className="card mt-6">
        <div className="card-header">Drift Reports</div>
        <div className="card-body">
          {loading && <p className="text-gray-500">Loading...</p>}
          {!loading && drift.length === 0 && <p className="text-gray-500">No drift reports yet. Run a monitoring check.</p>}
          {drift.length > 0 && (
            <table className="table">
              <thead>
                <tr>
                  <th>Report ID</th>
                  <th>Overall PSI</th>
                  <th>Composite</th>
                  <th>Prediction PSI</th>
                  <th>Categorical</th>
                  <th>Severity</th>
                  <th>Drifted Features</th>
                  <th>Computed</th>
                </tr>
              </thead>
              <tbody>
                {drift.map((d) => (
                  <Fragment key={d.report_id}>
                    <tr key={d.report_id}>
                      <td className="font-mono text-xs">
                        <button
                          className="text-blue-600 underline"
                          onClick={() => setExpandedReport(expandedReport === d.report_id ? null : d.report_id)}
                        >
                          {d.report_id}
                        </button>
                      </td>
                      <td className="font-mono">{d.overall_psi?.toFixed(4)}</td>
                      <td className="font-mono">{d.composite_drift_score?.toFixed(4) ?? '-'}</td>
                      <td className="font-mono">{d.prediction_drift?.psi?.toFixed(4) ?? '-'}</td>
                      <td>{d.categorical_scores?.length || 0}</td>
                      <td>
                        <span className={`status-badge ${d.severity === 'none' ? 'status-pass' : d.severity === 'moderate' ? 'status-warn' : d.severity === 'severe' ? 'status-fail' : 'status-warn'}`}>
                          {d.severity}
                        </span>
                      </td>
                      <td>{d.drifted_features}/{d.feature_count}</td>
                      <td className="text-xs text-gray-500">{d.computed_at?.slice(0, 19)}</td>
                    </tr>
                    {expandedReport === d.report_id && (
                      <tr>
                        <td colSpan={8}>
                          <div className="p-3 bg-gray-50 rounded-lg text-sm">
                            <div className="font-semibold">Diagnostics</div>
                            <div className="mt-2">
                              <div className="text-xs text-gray-500">Top Drifting Features</div>
                              <div className="mt-1">
                                {(d.diagnostics?.top_drifting_features || []).map((f: any) => (
                                  <span key={f.feature} className="inline-block mr-2 mb-1 px-2 py-1 bg-white border rounded">
                                    {f.feature} ({f.psi?.toFixed(3)})
                                  </span>
                                ))}
                              </div>
                            </div>
                            <div className="mt-2">
                              <div className="text-xs text-gray-500">Root Cause Hints</div>
                              <div>{(d.diagnostics?.root_cause_hints || []).join(', ') || 'N/A'}</div>
                            </div>
                            <div className="mt-4">
                              <div className="text-xs text-gray-500">Numeric Feature Histograms (ref vs current)</div>
                              {Object.entries(d.diagnostics?.histograms?.numeric || {}).length === 0 && (
                                <div className="text-xs text-gray-400 mt-1">No numeric histograms available.</div>
                              )}
                              {Object.entries(d.diagnostics?.histograms?.numeric || {}).map(([feat, h]: any) => (
                                <div key={feat} className="mt-2">
                                  <div className="text-xs font-semibold">{feat}</div>
                                  <div className="flex gap-4 mt-1">
                                    <div className="flex-1">
                                      <div className="text-[10px] text-gray-500">Reference</div>
                                      {renderHistogram(h.ref_counts)}
                                    </div>
                                    <div className="flex-1">
                                      <div className="text-[10px] text-gray-500">Current</div>
                                      {renderHistogram(h.cur_counts)}
                                    </div>
                                  </div>
                                </div>
                              ))}
                            </div>
                            <div className="mt-4">
                              <div className="text-xs text-gray-500">Categorical Frequencies (ref vs current)</div>
                              {Object.entries(d.diagnostics?.histograms?.categorical || {}).length === 0 && (
                                <div className="text-xs text-gray-400 mt-1">No categorical frequencies available.</div>
                              )}
                              {Object.entries(d.diagnostics?.histograms?.categorical || {}).map(([feat, h]: any) => (
                                <div key={feat} className="mt-2">
                                  <div className="text-xs font-semibold">{feat}</div>
                                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2 mt-1">
                                    <div className="text-[10px] text-gray-500">Reference</div>
                                    <div className="text-[10px] text-gray-500">Current</div>
                                    {(h.categories || []).slice(0, 8).map((c: any, idx: number) => (
                                      <Fragment key={`${feat}-${c}`}>
                                        <div className="text-xs">{c}: {h.ref_counts?.[idx] ?? 0}</div>
                                        <div className="text-xs">{c}: {h.cur_counts?.[idx] ?? 0}</div>
                                      </Fragment>
                                    ))}
                                  </div>
                                </div>
                              ))}
                            </div>
                            <div className="mt-4">
                              <div className="text-xs text-gray-500">Prediction & Confidence Drift (ref vs current)</div>
                              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-1">
                                <div>
                                  <div className="text-[10px] text-gray-500">Prediction</div>
                                  {d.diagnostics?.histograms?.prediction
                                    ? (
                                      <div className="flex gap-4">
                                        <div className="flex-1">{renderHistogram(d.diagnostics.histograms.prediction.ref_counts)}</div>
                                        <div className="flex-1">{renderHistogram(d.diagnostics.histograms.prediction.cur_counts)}</div>
                                      </div>
                                    ) : <div className="text-xs text-gray-400">No prediction histogram.</div>}
                                </div>
                                <div>
                                  <div className="text-[10px] text-gray-500">Confidence</div>
                                  {d.diagnostics?.histograms?.confidence
                                    ? (
                                      <div className="flex gap-4">
                                        <div className="flex-1">{renderHistogram(d.diagnostics.histograms.confidence.ref_counts)}</div>
                                        <div className="flex-1">{renderHistogram(d.diagnostics.histograms.confidence.cur_counts)}</div>
                                      </div>
                                    ) : <div className="text-xs text-gray-400">No confidence histogram.</div>}
                                </div>
                              </div>
                            </div>
                            <div className="mt-4">
                              <div className="text-xs text-gray-500">Latency (current window)</div>
                              {d.diagnostics?.histograms?.latency
                                ? renderHistogram(d.diagnostics.histograms.latency.counts)
                                : <div className="text-xs text-gray-400">No latency histogram.</div>}
                            </div>
                          </div>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Retraining Recommendations */}
      <div className="card mt-6">
        <div className="card-header">Retraining Recommendations</div>
        <div className="card-body">
          {retraining.length === 0 && <p className="text-gray-500">No pending retraining recommendations.</p>}
          {retraining.length > 0 && (
            <table className="table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Model</th>
                  <th>Severity</th>
                  <th>Consecutive</th>
                  <th>Status</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {retraining.map((r) => (
                  <tr key={r.recommendation_id}>
                    <td className="font-mono text-xs">{r.recommendation_id}</td>
                    <td className="font-mono text-xs">{r.model_version_id}</td>
                    <td>{r.severity}</td>
                    <td>{r.consecutive_critical}</td>
                    <td>{r.status}</td>
                    <td className="text-xs text-gray-500">{r.created_at?.slice(0, 19)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Performance Reports */}
      <div className="card mt-6">
        <div className="card-header">Performance Reports</div>
        <div className="card-body">
          {!loading && perf.length === 0 && <p className="text-gray-500">No performance reports yet. Ingest labels first.</p>}
          {perf.length > 0 && (
            <table className="table">
              <thead>
                <tr>
                  <th>Report ID</th>
                  <th>Labels Ingested</th>
                  <th>AUC</th>
                  <th>Accuracy</th>
                  <th>Computed</th>
                </tr>
              </thead>
              <tbody>
                {perf.map((p) => (
                  <tr key={p.report_id}>
                    <td className="font-mono text-xs">{p.report_id}</td>
                    <td>{p.labels_ingested}</td>
                    <td className="font-mono">{p.metrics?.auc_roc?.toFixed(4) || '-'}</td>
                    <td className="font-mono">{p.metrics?.accuracy?.toFixed(4) || '-'}</td>
                    <td className="text-xs text-gray-500">{p.computed_at?.slice(0, 19)}</td>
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
