import React from 'react';

export default function AIDiagnosis({ diagnosis, onDiagnose, loading = false }) {
  if (!diagnosis && !loading) {
    return (
      <div className="card-styled ai-diagnosis-card">
        <div className="section-title-row">
          <h4>🤖 NetSage AI Diagnosis Engine (Layer 5)</h4>
          {onDiagnose && (
            <button onClick={onDiagnose} className="btn btn-primary btn-sm">
              ✨ Run AI Diagnosis
            </button>
          )}
        </div>
        <div className="empty-state-box">
          <p>No AI diagnosis generated yet. Click "Run AI Diagnosis" to analyze evidence.</p>
        </div>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="card-styled ai-diagnosis-card loading-box">
        <div className="spinner"></div>
        <p>🧠 NetSage AI is analyzing Cisco show evidence and grounding reasoning...</p>
      </div>
    );
  }

  const confidencePct = Math.round((diagnosis.confidence || 0.8) * 100);
  const evidenceList = Array.isArray(diagnosis.evidence)
    ? diagnosis.evidence
    : typeof diagnosis.evidence === 'string'
    ? JSON.parse(diagnosis.evidence || '[]')
    : [];

  const fixSteps = Array.isArray(diagnosis.fix_steps)
    ? diagnosis.fix_steps
    : typeof diagnosis.fix_steps === 'string'
    ? JSON.parse(diagnosis.fix_steps || '[]')
    : [];

  return (
    <div className="card-styled ai-diagnosis-card">
      <div className="section-title-row">
        <div className="title-with-badge">
          <h4>🤖 NetSage AI Diagnosis Engine (Layer 5)</h4>
          <span className="badge badge-ai">Gemini Grounded</span>
        </div>
        {onDiagnose && (
          <button onClick={onDiagnose} className="btn btn-outline btn-sm">
            🔄 Re-Diagnose
          </button>
        )}
      </div>

      <div className="ai-metrics-banner">
        <div className="metric-pill">
          <span className="metric-label">Confidence</span>
          <span className={`metric-val ${confidencePct >= 85 ? 'val-high' : confidencePct >= 65 ? 'val-med' : 'val-low'}`}>
            {confidencePct}%
          </span>
        </div>
        <div className="metric-pill">
          <span className="metric-label">OSI Layer</span>
          <span className="metric-val">{diagnosis.osi_layer || 'Layer 3'}</span>
        </div>
        <div className="metric-pill">
          <span className="metric-label">Severity</span>
          <span className="metric-val">{diagnosis.severity || 'High'}</span>
        </div>
        <div className="metric-pill">
          <span className="metric-label">Next Command</span>
          <span className="metric-val code-font">{diagnosis.next_command || 'show ip route'}</span>
        </div>
      </div>

      <div className="diagnosis-body">
        <div className="root-cause-block">
          <h5>🎯 Diagnosed Root Cause:</h5>
          <p className="root-cause-text">{diagnosis.root_cause}</p>
        </div>

        {diagnosis.reasoning_summary && (
          <div className="reasoning-block">
            <h5>💡 Reasoning & Evidence Grounding:</h5>
            <p className="reasoning-text">{diagnosis.reasoning_summary}</p>
          </div>
        )}

        {evidenceList.length > 0 && (
          <div className="evidence-citations-block">
            <h5>📑 Evidence Cited from Packet Tracer:</h5>
            <ul>
              {evidenceList.map((ev, i) => (
                <li key={i}>{ev}</li>
              ))}
            </ul>
          </div>
        )}

        {fixSteps.length > 0 && (
          <div className="fix-steps-block">
            <h5>🛠️ Recommended Fix Steps (Cisco IOS Commands):</h5>
            <ol>
              {fixSteps.map((step, i) => (
                <li key={i}>
                  <code>{step}</code>
                </li>
              ))}
            </ol>
          </div>
        )}
      </div>
    </div>
  );
}
