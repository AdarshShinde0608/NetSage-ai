import { useEffect, useState } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { casesApi, reviewApi } from '../api/client';

export default function HumanReview({ listMode }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const [caseData, setCaseData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [decision, setDecision] = useState('');
  const [finalDiag, setFinalDiag] = useState('');
  const [reason, setReason] = useState('');
  const [reviewer, setReviewer] = useState('Human Reviewer');
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');

  // Verification state
  const [showVerify, setShowVerify] = useState(false);
  const [pingResult, setPingResult] = useState('PASS');
  const [routePresent, setRoutePresent] = useState(true);
  const [ifaceStatus, setIfaceStatus] = useState('UP');
  const [networkStatus, setNetworkStatus] = useState('RESOLVED');
  const [verifyNotes, setVerifyNotes] = useState('');
  const [verified, setVerified] = useState(false);

  useEffect(() => {
    if (!id) return;
    casesApi.get(id)
      .then(setCaseData)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, [id]);

  const handleSubmit = async () => {
    if (!decision) return setError('Select a decision first.');
    if (decision === 'EDITED' && !finalDiag.trim()) return setError('Provide the corrected diagnosis.');

    setSubmitting(true);
    setError('');
    try {
      await reviewApi.submit(id, {
        decision,
        final_diagnosis: finalDiag || caseData?.diagnosis?.root_cause,
        reason,
        reviewer,
      });
      setSuccess(true);
      if (decision === 'ACCEPTED') setShowVerify(true);
    } catch (e) {
      setError(e.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleVerify = async () => {
    try {
      await reviewApi.verify(id, {
        ping_result: pingResult,
        route_present: routePresent,
        interface_status: ifaceStatus,
        network_status: networkStatus,
        notes: verifyNotes,
      });
      setVerified(true);
    } catch (e) {
      setError(e.message);
    }
  };

  if (loading) return <div className="loading-center"><div className="spinner" /><span>Loading…</span></div>;
  if (!caseData && id) return <div className="alert alert-danger">Case not found.</div>;

  const { case: c, diagnosis: d, review: existing } = caseData || {};
  const fixSteps = d?.fix_steps ? JSON.parse(d.fix_steps) : [];
  const evidence = d?.evidence ? JSON.parse(d.evidence) : [];

  if (existing) {
    return (
      <div className="animate-fade-in">
        <div className="page-header">
          <h1 className="page-title">👤 Human Review</h1>
          <p className="page-subtitle">Case {id} has already been reviewed.</p>
        </div>
        <div className="card">
          <div className="section-header">
            <div className="section-title">Review on record</div>
            <span className={`badge badge-${existing.decision?.toLowerCase()}`}>{existing.decision}</span>
          </div>
          <div className="grid-2">
            <div>
              <div className="form-label">AI Diagnosis</div>
              <p style={{ fontSize: 14 }}>{existing.ai_diagnosis}</p>
            </div>
            <div>
              <div className="form-label">Final Diagnosis</div>
              <p style={{ fontSize: 14, color: 'var(--accent-green)' }}>{existing.final_diagnosis}</p>
            </div>
          </div>
          {existing.reason && <><div className="divider" /><div className="form-label">Notes</div><p style={{ fontSize: 13 }}>{existing.reason}</p></>}
          <div style={{ marginTop: 16 }}>
            <button className="btn btn-ghost btn-sm" onClick={() => navigate(`/cases/${id}`)}>← Back to Case</button>
          </div>
        </div>
      </div>
    );
  }

  if (!d) {
    return (
      <div className="animate-fade-in">
        <div className="page-header">
          <h1 className="page-title">👤 Human Review — {id}</h1>
        </div>
        <div className="alert alert-warning">
          ⚠ No diagnosis yet. <Link to={`/cases/${id}`} style={{ color: 'var(--accent-yellow)', fontWeight: 600 }}>Run diagnosis first →</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 8 }}>
          <button className="btn btn-ghost btn-sm" onClick={() => navigate(`/cases/${id}`)}>← Back</button>
          <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent-blue)', fontWeight: 700 }}>{id}</span>
        </div>
        <h1 className="page-title">👤 Human Review Panel</h1>
        <p className="page-subtitle">{c?.symptom}</p>
      </div>

      {!success ? (
        <div className="review-panel">
          <div className="review-panel-header">
            <span style={{ fontWeight: 600, color: 'var(--text-primary)' }}>Review AI Diagnosis</span>
            <span className={`badge badge-${(d.comparison_status || '').toLowerCase() || 'pending'}`}>
              {d.comparison_status || 'PENDING'} — AI vs Python
            </span>
          </div>

          <div className="review-panel-body">
            <div className="grid-2" style={{ marginBottom: 24 }}>
              {/* AI Diagnosis */}
              <div>
                <div className="form-label">🤖 AI Root Cause</div>
                <div style={{ fontSize: 15, fontWeight: 600, color: 'var(--text-primary)', marginBottom: 8 }}>{d.root_cause}</div>
                <div className="confidence-bar">
                  <div className="confidence-track">
                    <div className="confidence-fill" style={{ width: `${(d.confidence || 0) * 100}%` }} />
                  </div>
                  <span className="confidence-label">{Math.round((d.confidence || 0) * 100)}%</span>
                </div>
                <div style={{ marginTop: 12 }}>
                  <div className="form-label">Evidence</div>
                  {evidence.map((e, i) => (
                    <div key={i} style={{ fontSize: 12, color: 'var(--text-secondary)', padding: '4px 0', borderBottom: '1px solid var(--border)' }}>📌 {e}</div>
                  ))}
                </div>
              </div>

              {/* Python Findings */}
              <div>
                <div className="form-label">🐍 Python Rule Engine</div>
                {d.python_raw && (() => {
                  try {
                    const pr = JSON.parse(d.python_raw);
                    const failed = pr.findings?.filter(f => f.status === 'FAIL') || [];
                    return failed.length === 0
                      ? <div className="alert alert-success">✓ No issues detected</div>
                      : failed.map((f, i) => (
                          <div key={i} className="finding-item fail" style={{ marginBottom: 8 }}>
                            <span>🔴</span>
                            <div>
                              <div style={{ fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--accent-red)' }}>{f.rule}</div>
                              <div style={{ fontSize: 12 }}>{f.finding}</div>
                            </div>
                          </div>
                        ));
                  } catch { return null; }
                })()}

                <div style={{ marginTop: 12 }}>
                  <div className="form-label">Recommended Fix</div>
                  {fixSteps.map((s, i) => (
                    <div key={i} style={{ fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--accent-cyan)', padding: '3px 0' }}>{i + 1}. {s}</div>
                  ))}
                </div>
              </div>
            </div>

            {/* Decision Form */}
            <div className="divider" />
            <div className="form-group">
              <div className="form-label">Reviewer Name</div>
              <input className="form-input" value={reviewer} onChange={e => setReviewer(e.target.value)} style={{ maxWidth: 300 }} />
            </div>

            {decision === 'EDITED' && (
              <div className="form-group">
                <div className="form-label">✏️ Corrected Diagnosis</div>
                <input className="form-input" placeholder="Enter the correct root cause…" value={finalDiag} onChange={e => setFinalDiag(e.target.value)} />
              </div>
            )}

            <div className="form-group">
              <div className="form-label">Notes / Reasoning (optional)</div>
              <textarea className="form-textarea" placeholder="Explain your decision or add notes…" value={reason} onChange={e => setReason(e.target.value)} />
            </div>

            {error && <div className="alert alert-danger">⚠ {error}</div>}

            <div className="review-actions">
              <button className="btn btn-success" onClick={() => { setDecision('ACCEPTED'); setTimeout(handleSubmit, 0); }} disabled={submitting}>
                ✅ Accept
              </button>
              <button className="btn btn-warning" onClick={() => setDecision('EDITED')} disabled={submitting}>
                ✏️ Edit
              </button>
              {decision === 'EDITED' && (
                <button className="btn btn-primary" onClick={handleSubmit} disabled={submitting}>
                  {submitting ? 'Saving…' : 'Save Edit'}
                </button>
              )}
              <button className="btn btn-danger" onClick={() => { setDecision('REJECTED'); setTimeout(handleSubmit, 0); }} disabled={submitting}>
                ❌ Reject
              </button>
            </div>
          </div>
        </div>
      ) : (
        <div>
          <div className="alert alert-success">✅ Review submitted: <strong>{decision}</strong></div>

          {showVerify && (
            <div className="card" style={{ marginTop: 24 }}>
              <div className="section-title" style={{ marginBottom: 16 }}>🔬 Post-Fix Verification</div>
              <p style={{ fontSize: 13, color: 'var(--text-secondary)', marginBottom: 16 }}>Apply the fix in Packet Tracer, then record the results below.</p>
              <div className="grid-2">
                <div className="form-group">
                  <div className="form-label">Ping Result</div>
                  <select className="form-select" value={pingResult} onChange={e => setPingResult(e.target.value)}>
                    <option value="PASS">PASS ✓</option>
                    <option value="FAIL">FAIL ✗</option>
                    <option value="NOT_TESTED">Not Tested</option>
                  </select>
                </div>
                <div className="form-group">
                  <div className="form-label">Route Present</div>
                  <select className="form-select" value={routePresent} onChange={e => setRoutePresent(e.target.value === 'true')}>
                    <option value="true">Yes</option>
                    <option value="false">No</option>
                  </select>
                </div>
                <div className="form-group">
                  <div className="form-label">Interface Status</div>
                  <select className="form-select" value={ifaceStatus} onChange={e => setIfaceStatus(e.target.value)}>
                    <option value="UP">UP</option>
                    <option value="DOWN">DOWN</option>
                    <option value="N/A">N/A</option>
                  </select>
                </div>
                <div className="form-group">
                  <div className="form-label">Network Status</div>
                  <select className="form-select" value={networkStatus} onChange={e => setNetworkStatus(e.target.value)}>
                    <option value="RESOLVED">RESOLVED ✓</option>
                    <option value="UNRESOLVED">UNRESOLVED</option>
                    <option value="PARTIALLY_RESOLVED">PARTIALLY RESOLVED</option>
                  </select>
                </div>
              </div>
              <div className="form-group">
                <div className="form-label">Notes</div>
                <textarea className="form-textarea" value={verifyNotes} onChange={e => setVerifyNotes(e.target.value)} placeholder="e.g. 'ping 192.168.30.10 — 5/5 success'" />
              </div>
              {!verified
                ? <button className="btn btn-primary" onClick={handleVerify}>💾 Save Verification</button>
                : <div className="alert alert-success">✅ Verification recorded! Network status: {networkStatus}</div>
              }
            </div>
          )}

          <div style={{ marginTop: 24 }}>
            <button className="btn btn-ghost" onClick={() => navigate('/cases')}>← Back to Cases</button>
          </div>
        </div>
      )}
    </div>
  );
}
