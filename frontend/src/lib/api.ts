const API = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8024';

export async function apiFetch<T>(path: string): Promise<T> {
  const res = await fetch(`${API}${path}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || res.statusText);
  }
  return res.json();
}

export async function apiPost<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || res.statusText);
  }
  return res.json();
}

export async function apiPut<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || res.statusText);
  }
  return res.json();
}

// --- Registry ---
export const getModels = (params?: string) => apiFetch<any[]>(`/registry/models${params ? `?${params}` : ''}`);
export const getModel = (id: string) => apiFetch<any>(`/registry/models/${id}`);
export const getDatasets = () => apiFetch<any[]>('/registry/datasets');
export const getDataset = (id: string) => apiFetch<any>(`/registry/datasets/${id}`);
export const generateDataset = (body: any) => apiPost<any>('/registry/datasets/generate', body);
export const getPolicies = () => apiFetch<any[]>('/registry/policies');

// --- Training ---
export const trainModel = (body: any) => apiPost<any>('/train/jobs', body);

// --- Promotion ---
export const requestPromotion = (id: string, body: any) => apiPost<any>(`/registry/models/${id}/request-promotion`, body);

// --- Approvals ---
export const getApprovals = (status?: string) => apiFetch<any[]>(`/approvals${status ? `?status=${status}` : ''}`);
export const approveRequest = (id: string, body: any) => apiPost<any>(`/approvals/${id}/approve`, body);
export const rejectRequest = (id: string, body: any) => apiPost<any>(`/approvals/${id}/reject`, body);

// --- Audit ---
export const getAuditEvents = (params?: string) => apiFetch<any>(`/audit/events${params ? `?${params}` : ''}`);

// --- Deployments ---
export const activateDeployment = (body: any) => apiPost<any>('/deployments/activate', body);
export const getActiveDeployment = () => apiFetch<any>('/deployments/active');
export const rollbackDeployment = () => apiPost<any>('/deployments/rollback');

// --- Cases ---
export const createCase = (body: any) => apiPost<any>('/cases', body);
export const runCase = (id: string) => apiPost<any>(`/cases/${id}/run`);
export const getCases = () => apiFetch<any[]>('/cases');

// --- Runs ---
export const getRuns = () => apiFetch<any[]>('/runs');
export const getRunTrace = (id: string) => apiFetch<any>(`/runs/${id}/trace`);

// --- Monitoring ---
export const getAlerts = (status?: string) => apiFetch<any[]>(`/monitoring/alerts${status ? `?status=${status}` : ''}`);
export const getDriftReports = () => apiFetch<any[]>('/monitoring/drift');
export const getPerformanceReports = () => apiFetch<any[]>('/monitoring/performance');
export const getSLIs = () => apiFetch<any>('/monitoring/slis');
export const getMonitors = () => apiFetch<any[]>('/monitoring/monitors');
export const runMonitoringCheck = () => apiPost<any>('/monitoring/check');
export const runWindowedCheck = (body: any) => apiPost<any>('/monitoring/check/windowed', body);
export const createContract = (body: any) => apiPost<any>('/monitoring/contracts', body);
export const getContracts = () => apiFetch<any[]>('/monitoring/contracts');
export const computeBaseline = (contractId: string, body: any) => apiPost<any>(`/monitoring/baselines/${contractId}`, body);
export const getBaselines = () => apiFetch<any[]>('/monitoring/baselines');
export const getRetrainingRecommendations = (params?: string) => apiFetch<any[]>(`/monitoring/retraining${params ? `?${params}` : ''}`);
export const getDriftDiagnostics = (reportId: string) => apiFetch<any>(`/monitoring/diagnostics/${reportId}`);

// --- Labels ---
export const ingestLabels = (body: any) => apiPost<any>('/labels/ingest', body);

// --- Evidence ---
export const generateEvidence = (runId: string) => apiPost<any>(`/evidence/${runId}/generate`);
export const getEvidence = (runId: string) => apiFetch<any>(`/evidence/${runId}`);

// --- Replay ---
export const replayRun = (runId: string) => apiPost<any>(`/replay/${runId}`);

// --- Demo ---
export const seedDemo = () => apiPost<any>('/demo/seed');
export const runFullDemo = () => apiPost<any>('/demo/run-full');
