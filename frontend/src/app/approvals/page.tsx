'use client';

import { useEffect, useState } from 'react';
import { getApprovals, approveRequest, rejectRequest } from '@/lib/api';

export default function ApprovalsPage() {
  const [approvals, setApprovals] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    getApprovals()
      .then(setApprovals)
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const handleApprove = async (id: string) => {
    try {
      await approveRequest(id, { approver: 'user:reviewer', reason: 'Approved via console' });
      setMsg('Approval granted');
      load();
    } catch (e: any) { setMsg(e.message); }
  };

  const handleReject = async (id: string) => {
    try {
      await rejectRequest(id, { approver: 'user:reviewer', reason: 'Rejected via console' });
      setMsg('Approval rejected');
      load();
    } catch (e: any) { setMsg(e.message); }
  };

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Approvals Inbox</div>
          <div className="header-subtitle">Maker/checker approval workflow</div>
        </div>
      </div>

      {msg && <div className="mt-4 p-3 bg-blue-50 border border-blue-200 rounded-lg text-sm">{msg}</div>}

      <div className="card mt-6">
        <div className="card-header">Approval Requests</div>
        <div className="card-body">
          {loading && <p className="text-gray-500">Loading...</p>}
          {!loading && approvals.length === 0 && <p className="text-gray-500">No approval requests.</p>}
          {approvals.length > 0 && (
            <table className="table">
              <thead>
                <tr>
                  <th>Approval ID</th>
                  <th>Model</th>
                  <th>Target Stage</th>
                  <th>Requester</th>
                  <th>Status</th>
                  <th>Gates</th>
                  <th>Failed Gates</th>
                  <th>Created</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {approvals.map((a) => (
                  <tr key={a.approval_id}>
                    <td className="font-mono text-xs">{a.approval_id}</td>
                    <td className="font-mono text-xs">{a.model_version_id}</td>
                    <td>{a.target_stage}</td>
                    <td className="text-xs">{a.requester}</td>
                    <td>
                      <span className={`status-badge status-${a.status === 'approved' ? 'approved' : a.status === 'rejected' ? 'rejected' : 'pending'}`}>
                        {a.status}
                      </span>
                    </td>
                    <td>
                      {a.gate_results && (
                        <span className="text-xs">
                          {a.gate_results.filter((g: any) => g.passed).length}/{a.gate_results.length} passed
                        </span>
                      )}
                    </td>
                    <td className="text-xs">
                      {a.gate_results && a.gate_results.filter((g: any) => !g.passed).length > 0 ? (
                        <div className="space-y-1">
                          {a.gate_results.filter((g: any) => !g.passed).slice(0, 2).map((g: any, i: number) => (
                            <div key={i} className="text-red-600">{g.gate_name}</div>
                          ))}
                          {a.gate_results.filter((g: any) => !g.passed).length > 2 && (
                            <div className="text-gray-500">+{a.gate_results.filter((g: any) => !g.passed).length - 2} more</div>
                          )}
                        </div>
                      ) : (
                        <span className="text-gray-400">—</span>
                      )}
                    </td>
                    <td className="text-xs text-gray-500">{a.created_at?.slice(0, 19)}</td>
                    <td className="space-x-2">
                      {a.status === 'pending' && (
                        <>
                          <button className="button primary text-xs" onClick={() => handleApprove(a.approval_id)}>Approve</button>
                          <button className="button text-xs" onClick={() => handleReject(a.approval_id)}>Reject</button>
                        </>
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
