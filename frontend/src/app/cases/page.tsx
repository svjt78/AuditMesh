'use client';

import { useState } from 'react';
import { createCase, runCase } from '@/lib/api';

const SAMPLE_FEATURES = {
  claim_amount: 15000,
  policy_tenure_days: 730,
  prior_claims_count: 2,
  claimant_age: 35,
  time_to_report_days: 5,
  injury_count: 1,
  witness_count: 2,
  annual_income: 65000,
  police_report_filed: 1,
  has_attorney: 0,
  loss_type: 'collision',
  state: 'CA',
  policy_type: 'standard',
  employment_status: 'employed',
  credit_score_band: 'good',
};

export default function CasesPage() {
  const [features, setFeatures] = useState(JSON.stringify(SAMPLE_FEATURES, null, 2));
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async () => {
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const parsed = JSON.parse(features);
      const caseRes = await createCase({ features: parsed });
      const runRes = await runCase(caseRes.case_id);
      setResult(runRes);
    } catch (e: any) {
      setError(e.message);
    }
    setLoading(false);
  };

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Case Intake</div>
          <div className="header-subtitle">Submit cases for scoring</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-6">
        <div className="card">
          <div className="card-header">Input Features</div>
          <div className="card-body">
            <textarea
              className="w-full h-80 font-mono text-sm border rounded-lg p-3"
              value={features}
              onChange={(e) => setFeatures(e.target.value)}
            />
            <button
              className="button primary mt-4 w-full justify-center"
              onClick={handleSubmit}
              disabled={loading}
            >
              {loading ? 'Scoring...' : 'Submit & Score'}
            </button>
            {error && <p className="text-red-500 text-sm mt-2">{error}</p>}
          </div>
        </div>

        <div className="card">
          <div className="card-header">Prediction Result</div>
          <div className="card-body">
            {!result && !loading && <p className="text-gray-500">Submit a case to see results</p>}
            {result && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="metric-card">
                    <div className="metric-label">Prediction</div>
                    <div className="metric-value">
                      {result.prediction?.class !== undefined
                        ? (result.prediction.class === 1 ? 'Fraud' : 'Legitimate')
                        : result.prediction?.value?.toFixed(2)}
                    </div>
                  </div>
                  {result.prediction?.probability !== undefined && (
                    <div className="metric-card">
                      <div className="metric-label">Probability</div>
                      <div className="metric-value">{(result.prediction.probability * 100).toFixed(1)}%</div>
                    </div>
                  )}
                </div>

                <div>
                  <h3 className="font-semibold text-sm mb-2">Run Details</h3>
                  <div className="text-sm space-y-1">
                    <div><span className="text-gray-500">Run ID:</span> <span className="font-mono text-xs">{result.run_id}</span></div>
                    <div><span className="text-gray-500">Model:</span> <span className="font-mono text-xs">{result.model_version_id}</span></div>
                    <div>
                      <a href={`/runs/${result.run_id}`} className="text-blue-600 hover:underline text-sm">View Run Trace</a>
                    </div>
                  </div>
                </div>

                {result.shap_top_features?.length > 0 && (
                  <div>
                    <h3 className="font-semibold text-sm mb-2">Top Contributing Features</h3>
                    <div className="space-y-1">
                      {result.shap_top_features.slice(0, 6).map((f: any, i: number) => (
                        <div key={i} className="flex justify-between text-sm p-1 bg-gray-50 rounded">
                          <span>{f.feature}</span>
                          <span className="font-mono">{f.mean_abs_shap.toFixed(4)}</span>
                        </div>
                      ))}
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
