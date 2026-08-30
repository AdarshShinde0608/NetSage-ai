import React from 'react';

export default function Comparison({ comparison }) {
  if (!comparison) return null;

  const status = comparison.status || 'AGREEMENT';
  let badgeClass = 'badge-success';
  let icon = '🤝';

  if (status === 'CONFLICT') {
    badgeClass = 'badge-danger';
    icon = '⚠️';
  } else if (status === 'PARTIAL AGREEMENT') {
    badgeClass = 'badge-warning';
    icon = '🔍';
  } else if (status === 'INSUFFICIENT EVIDENCE') {
    badgeClass = 'badge-neutral';
    icon = '❓';
  }

  return (
    <div className="card-styled comparison-card">
      <div className="comparison-banner">
        <div className="comparison-status-left">
          <span className="comparison-icon">{icon}</span>
          <div>
            <h4>AI vs. Python Comparison Engine (Layer 6)</h4>
            <span className={`badge ${badgeClass}`}>{status}</span>
          </div>
        </div>
        {comparison.confidence_match && (
          <div className="match-confidence">
            Match Score: {Math.round(comparison.confidence_match * 100)}%
          </div>
        )}
      </div>

      <div className="comparison-details-box">
        <p className="details-text">{comparison.details}</p>
        <div className="comparison-grid-summary">
          <div className="summary-side">
            <span className="side-title">🤖 AI Finding:</span>
            <span className="side-val">{comparison.ai_root_cause || 'N/A'}</span>
          </div>
          <div className="summary-divider">↔️</div>
          <div className="summary-side">
            <span className="side-title">🐍 Python Rule:</span>
            <span className="side-val">{comparison.python_primary_rule || 'ALL_PASS'}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
