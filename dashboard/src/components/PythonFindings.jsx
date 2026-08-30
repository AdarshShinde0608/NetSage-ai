import React from 'react';

export default function PythonFindings({ findings = [], onRunRules, loading = false }) {
  const failedList = findings.filter((f) => f.status === 'FAIL');
  const passedList = findings.filter((f) => f.status === 'PASS');

  return (
    <div className="card-styled python-findings-card">
      <div className="section-title-row">
        <div className="title-with-badge">
          <h4>🐍 Python Deterministic Rule Engine (Layer 4)</h4>
          <span className="badge badge-purple">Independent Validation</span>
        </div>
        {onRunRules && (
          <button
            onClick={onRunRules}
            disabled={loading}
            className="btn btn-secondary btn-sm"
          >
            {loading ? 'Running Rules...' : '⚡ Re-run Python Rules'}
          </button>
        )}
      </div>

      {findings.length === 0 ? (
        <div className="empty-state-box">
          <p>No rule findings executed yet. Click button above or run diagnosis.</p>
        </div>
      ) : (
        <div className="findings-container">
          <div className="findings-summary-pill">
            <span className={`status-tag ${failedList.length > 0 ? 'tag-fail' : 'tag-pass'}`}>
              {failedList.length > 0 ? `🚨 ${failedList.length} FAILING CHECK(S)` : '✅ ALL CHECKS PASS'}
            </span>
            <span className="info-text">{findings.length} total checks evaluated</span>
          </div>

          <div className="rules-list">
            {findings.map((f, idx) => {
              const isFail = f.status === 'FAIL';
              const ruleId = f.rule_id || f.rule || 'RULE';
              return (
                <div key={idx} className={`rule-item ${isFail ? 'rule-fail' : 'rule-pass'}`}>
                  <div className="rule-header">
                    <span className="rule-id">{ruleId}</span>
                    <span className={`rule-status-badge ${isFail ? 'badge-danger' : 'badge-success'}`}>
                      {f.status}
                    </span>
                  </div>

                  <p className="rule-desc">{f.finding || (f.evidence && f.evidence[0]) || 'Rule executed.'}</p>

                  {f.recommendation && (
                    <div className="rule-rec">
                      <strong>💡 Recommendation:</strong> {f.recommendation}
                    </div>
                  )}

                  {f.evidence && Array.isArray(f.evidence) && f.evidence.length > 0 && (
                    <div className="rule-evidence-chips">
                      {f.evidence.map((ev, i) => (
                        <span key={i} className="evidence-chip">
                          🔍 {ev}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
