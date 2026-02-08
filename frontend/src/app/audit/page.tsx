'use client';

import { useEffect, useState } from 'react';
import { getAuditEvents } from '@/lib/api';

export default function AuditPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('');
  const [selected, setSelected] = useState<any>(null);

  const load = (params?: string) => {
    setLoading(true);
    getAuditEvents(params)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const handleFilter = () => {
    load(filter ? `resource_type=${filter}` : undefined);
  };

  const events = data?.events || [];

  return (
    <div>
      <div className="app-header">
        <div>
          <div className="header-title">Audit Viewer</div>
          <div className="header-subtitle">Immutable append-only audit trail</div>
        </div>
        <div className="text-sm text-gray-500">
          Total events: {data?.total || 0}
        </div>
      </div>

      <div className="flex gap-2 mt-4">
        <select
          className="border rounded-lg px-3 py-2 text-sm"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        >
          <option value="">All resource types</option>
          <option value="model">Model</option>
          <option value="approval">Approval</option>
          <option value="run">Run</option>
          <option value="evidence">Evidence</option>
        </select>
        <button className="button text-sm" onClick={handleFilter}>Filter</button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-4">
        <div className="lg:col-span-2 card">
          <div className="card-header">Events</div>
          <div className="card-body">
            {loading && <p className="text-gray-500">Loading...</p>}
            {!loading && events.length === 0 && <p className="text-gray-500">No audit events yet.</p>}
            <div className="space-y-1">
              {events.map((e: any) => (
                <div
                  key={e.event_id}
                  className="p-2 border rounded cursor-pointer hover:bg-gray-50 text-sm transition"
                  onClick={() => setSelected(e)}
                >
                  <div className="flex justify-between">
                    <span className="font-mono text-xs text-blue-600">{e.action}</span>
                    <span className="text-xs text-gray-400">{e.timestamp?.slice(0, 19)}</span>
                  </div>
                  <div className="text-xs text-gray-500 mt-1">
                    {e.actor} | {e.resource_type}:{e.resource_id?.slice(0, 20)}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">Event Detail</div>
          <div className="card-body">
            {!selected && <p className="text-gray-500 text-sm">Select an event to view details</p>}
            {selected && (
              <div className="space-y-3 text-sm">
                <div><strong>Event ID:</strong> <span className="font-mono text-xs">{selected.event_id}</span></div>
                <div><strong>Action:</strong> {selected.action}</div>
                <div><strong>Actor:</strong> {selected.actor}</div>
                <div><strong>Resource:</strong> {selected.resource_type}:{selected.resource_id}</div>
                <div><strong>Timestamp:</strong> {selected.timestamp}</div>
                <div><strong>Content Hash:</strong> <span className="font-mono text-xs">{selected.content_hash?.slice(0, 32)}...</span></div>
                <div>
                  <strong>Details:</strong>
                  <pre className="mt-1 p-2 bg-gray-50 rounded text-xs overflow-x-auto">
                    {JSON.stringify(selected.details, null, 2)}
                  </pre>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
