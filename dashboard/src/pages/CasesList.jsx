import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { casesApi } from '../services/api';

const CATEGORIES = ['All', 'Routing', 'VLAN', 'IP', 'Gateway', 'Interface', 'DHCP', 'DNS', 'ACL', 'NAT', 'Wireless', 'STP', 'Security'];
const SEVERITIES = ['All', 'Critical', 'High', 'Medium', 'Low'];

function SeverityBadge({ severity }) {
  const cls = { Critical: 'badge-critical', High: 'badge-danger', Medium: 'badge-warning', Low: 'badge-neutral' };
  return <span className={`badge ${cls[severity] || 'badge-neutral'}`}>{severity}</span>;
}

function StatusBadge({ status }) {
  if (!status || status === 'OPEN') return <span className="badge badge-neutral">OPEN</span>;
  if (status === 'RESOLVED') return <span className="badge badge-success">RESOLVED</span>;
  if (status === 'REVIEWED') return <span className="badge badge-info">REVIEWED</span>;
  if (status === 'CORRECTED') return <span className="badge badge-warning">CORRECTED</span>;
  return <span className="badge badge-neutral">{status}</span>;
}

export default function CasesList() {
  const [cases, setCases] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [category, setCategory] = useState('All');
  const [severity, setSeverity] = useState('All');
  const [search, setSearch] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    setLoading(true);
    const params = {};
    if (category !== 'All') params.category = category;
    if (severity !== 'All') params.severity = severity;
    if (search) params.search = search;

    casesApi.list(params)
      .then(d => { setCases(d.cases || []); setTotal(d.total || 0); })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [category, severity, search]);

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">📋 Cisco Packet Tracer Cases</h1>
          <p className="page-subtitle">{total} troubleshooting scenarios in dataset (Section 16)</p>
        </div>
        <button className="btn btn-primary" onClick={() => navigate('/cases/new')}>
          + Create New Case
        </button>
      </div>

      {/* Filters */}
      <div style={{ marginBottom: 20 }}>
        <input
          className="text-input"
          placeholder="🔍 Search symptoms, root causes, case IDs, categories…"
          value={search}
          onChange={e => setSearch(e.target.value)}
          style={{ marginBottom: 12, maxWidth: 450 }}
        />
        <div className="filter-bar" style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 8 }}>
          {CATEGORIES.map(c => (
            <button key={c} className={`filter-chip${category === c ? ' active' : ''}`} onClick={() => setCategory(c)}>
              {c}
            </button>
          ))}
        </div>
        <div className="filter-bar" style={{ display: 'flex', gap: 6 }}>
          {SEVERITIES.map(s => (
            <button key={s} className={`filter-chip${severity === s ? ' active' : ''}`} onClick={() => setSeverity(s)}>
              {s}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="loading-center"><div className="spinner" /><span>Loading cases…</span></div>
      ) : (
        <div className="table-container card-styled">
          <table className="data-table">
            <thead>
              <tr>
                <th>Case ID</th>
                <th>Category</th>
                <th>Device</th>
                <th>Symptom</th>
                <th>OSI Layer</th>
                <th>Severity</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {cases.map(c => {
                const id = c.case_id || c.id;
                return (
                  <tr key={id} onClick={() => navigate(`/cases/${id}`)} style={{ cursor: 'pointer' }}>
                    <td><span className="case-id" style={{ fontWeight: 'bold', color: '#60a5fa' }}>{id}</span></td>
                    <td style={{ fontWeight: 500 }}>{c.category}</td>
                    <td><span className="badge badge-neutral">{c.device || 'R1'}</span></td>
                    <td style={{ maxWidth: 280, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {c.symptom}
                    </td>
                    <td>{c.osi_layer || 'Layer 3'}</td>
                    <td><SeverityBadge severity={c.severity || 'Medium'} /></td>
                    <td><StatusBadge status={c.status} /></td>
                    <td>
                      <button
                        className="btn btn-outline btn-sm"
                        onClick={(e) => {
                          e.stopPropagation();
                          navigate(`/cases/${id}`);
                        }}
                      >
                        Inspect & Diagnose →
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {cases.length === 0 && (
            <div style={{ padding: 48, textAlign: 'center', color: '#94a3b8' }}>
              No cases match the selected filters.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
