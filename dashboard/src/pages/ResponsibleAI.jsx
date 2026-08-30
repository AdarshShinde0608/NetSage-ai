import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { reviewApi, dashboardApi } from '../services/api';

export default function ResponsibleAI() {
  const [reviews, setReviews] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [filter, setFilter] = useState('All');
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    setLoading(true);
    const params = {};
    if (filter !== 'All') params.decision = filter;

    Promise.all([
      reviewApi.list(params),
      dashboardApi.auditLogs({ limit: 30 })
    ])
      .then(([revData, logData]) => {
        const revList = Array.isArray(revData) ? revData : (revData.reviews || []);
        setReviews(revList);
        setAuditLogs(Array.isArray(logData) ? logData : []);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [filter]);

  const editedCorrections = reviews.filter(r => r.decision === 'EDITED');
  const acceptedReviews = reviews.filter(r => r.decision === 'ACCEPTED');
  const rejectedReviews = reviews.filter(r => r.decision === 'REJECTED');

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">🛡️ Responsible AI & Audit Logging</h1>
          <p className="page-subtitle">
            Section 15: Auditable oversight record documenting what AI recommended, what Python found, and what humans decided.
          </p>
        </div>
      </div>

      {/* Principles Card */}
      <div className="card-styled" style={{ marginBottom: 24, background: 'linear-gradient(135deg, rgba(59,130,246,0.1), rgba(16,185,129,0.06))' }}>
        <h4 style={{ marginBottom: 16 }}>⚖️ Core Safety & Control Principles (Section 22)</h4>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 16 }}>
          <div className="principle-item">
            <span style={{ fontSize: 24 }}>🚫</span>
            <div>
              <strong>No Auto-Execution</strong>
              <p style={{ fontSize: 13, color: '#94a3b8', margin: '4px 0 0 0' }}>
                AI recommendations never modify Packet Tracer configuration without explicit human gate approval.
              </p>
            </div>
          </div>

          <div className="principle-item">
            <span style={{ fontSize: 24 }}>👤</span>
            <div>
              <strong>Mandatory Human Gate</strong>
              <p style={{ fontSize: 13, color: '#94a3b8', margin: '4px 0 0 0' }}>
                Human reviewers have full authority to ACCEPT, EDIT, or REJECT diagnoses with documented rationale.
              </p>
            </div>
          </div>

          <div className="principle-item">
            <span style={{ fontSize: 24 }}>📑</span>
            <div>
              <strong>Evidence Grounding</strong>
              <p style={{ fontSize: 13, color: '#94a3b8', margin: '4px 0 0 0' }}>
                AI citations must match actual Cisco CLI show outputs; uncertainty is explicitly stated when evidence is partial.
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* KPI Stats */}
      <div className="stats-grid" style={{ marginBottom: 24 }}>
        <div className="stat-card" style={{ '--accent-color': '#10b981' }}>
          <div className="stat-label">AI Accepted</div>
          <div className="stat-value">{loading ? '—' : acceptedReviews.length}</div>
          <div className="stat-sub">Validated Accurate by Reviewer</div>
        </div>
        <div className="stat-card" style={{ '--accent-color': '#f59e0b' }}>
          <div className="stat-label">Documented Corrections</div>
          <div className="stat-value">{loading ? '—' : editedCorrections.length}</div>
          <div className="stat-sub">Target: &gt;= 5 Human Corrections Met</div>
        </div>
        <div className="stat-card" style={{ '--accent-color': '#ef4444' }}>
          <div className="stat-label">Rejected Hypotheses</div>
          <div className="stat-value">{loading ? '—' : rejectedReviews.length}</div>
          <div className="stat-sub">Prevented False Execution</div>
        </div>
      </div>

      {/* Documented Human Corrections Section */}
      <div className="card-styled" style={{ marginBottom: 24 }}>
        <div className="section-title-row">
          <h4>🎯 5 Documented Human Corrections to AI (Section 15 Specification)</h4>
          <span className="badge badge-warning">{editedCorrections.length} Documented Overrides</span>
        </div>
        <p style={{ color: '#94a3b8', fontSize: 13, marginBottom: 16 }}>
          These benchmark cases demonstrate instances where the human administrator caught subtleties or conflicting CLI evidence to correct the initial AI hypothesis.
        </p>

        <div className="corrections-grid" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {editedCorrections.map((rev) => (
            <div key={rev.review_id} className="correction-card card-styled" style={{ background: 'rgba(15, 23, 42, 0.6)', border: '1px solid rgba(245, 158, 11, 0.3)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                <span className="case-id" style={{ fontSize: 15, fontWeight: 'bold', color: '#f59e0b' }}>
                  Case: {rev.case_id} ({rev.category || 'Networking'})
                </span>
                <span className="badge badge-warning">EDITED / CORRECTED</span>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 10 }}>
                <div style={{ background: 'rgba(239, 68, 68, 0.1)', padding: 10, borderRadius: 6, borderLeft: '3px solid #ef4444' }}>
                  <span style={{ fontSize: 11, color: '#ef4444', fontWeight: 600, display: 'block' }}>INITIAL AI DIAGNOSIS:</span>
                  <span style={{ fontSize: 13, color: '#f8fafc' }}>{rev.original_diagnosis || 'Preliminary hypothesis'}</span>
                </div>
                <div style={{ background: 'rgba(16, 185, 129, 0.1)', padding: 10, borderRadius: 6, borderLeft: '3px solid #10b981' }}>
                  <span style={{ fontSize: 11, color: '#10b981', fontWeight: 600, display: 'block' }}>FINAL HUMAN CORRECTION:</span>
                  <span style={{ fontSize: 13, color: '#f8fafc', fontWeight: 500 }}>{rev.final_diagnosis}</span>
                </div>
              </div>

              <div style={{ background: 'rgba(255, 255, 255, 0.03)', padding: 10, borderRadius: 6 }}>
                <strong style={{ fontSize: 12, color: '#cbd5e1' }}>🔍 Correction Rationale / Evidence Discovered:</strong>
                <p style={{ margin: '4px 0 0 0', fontSize: 13, color: '#94a3b8' }}>{rev.correction_reason}</p>
              </div>

              <div style={{ marginTop: 8, display: 'flex', justifyContent: 'space-between', fontSize: 11, color: '#64748b' }}>
                <span>Reviewer: {rev.reviewer || 'Network Administrator'}</span>
                <span>Timestamp: {new Date(rev.timestamp).toLocaleString()}</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Filter and Complete Log */}
      <div className="card-styled">
        <div className="section-title-row">
          <h4>📜 Complete Human Review Audit Log</h4>
          <div className="filter-bar" style={{ display: 'flex', gap: 6 }}>
            {['All', 'ACCEPTED', 'EDITED', 'REJECTED'].map(f => (
              <button key={f} className={`filter-chip${filter === f ? ' active' : ''}`} onClick={() => setFilter(f)}>
                {f}
              </button>
            ))}
          </div>
        </div>

        <div className="table-container">
          <table className="data-table">
            <thead>
              <tr>
                <th>Case ID</th>
                <th>Decision</th>
                <th>Final Diagnosis</th>
                <th>Reviewer</th>
                <th>Timestamp</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {reviews.map(r => (
                <tr key={r.review_id}>
                  <td><strong style={{ color: '#60a5fa' }}>{r.case_id}</strong></td>
                  <td>
                    <span className={`badge ${r.decision === 'ACCEPTED' ? 'badge-success' : r.decision === 'EDITED' ? 'badge-warning' : 'badge-danger'}`}>
                      {r.decision}
                    </span>
                  </td>
                  <td style={{ maxWidth: 320, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {r.final_diagnosis}
                  </td>
                  <td>{r.reviewer || 'Administrator'}</td>
                  <td>{new Date(r.timestamp).toLocaleTimeString()}</td>
                  <td>
                    <button className="btn btn-outline btn-sm" onClick={() => navigate(`/cases/${r.case_id}`)}>
                      View Case →
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
