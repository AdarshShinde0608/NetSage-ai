import React, { useState } from 'react';

export default function ReviewPanel({ caseId, aiDiagnosis, currentReview, onSubmitReview }) {
  const [decision, setDecision] = useState('ACCEPTED');
  const [finalDiagnosis, setFinalDiagnosis] = useState(
    aiDiagnosis ? aiDiagnosis.root_cause : ''
  );
  const [correctionReason, setCorrectionReason] = useState('');
  const [reviewer, setReviewer] = useState('Network Administrator');
  const [submitted, setSubmitted] = useState(!!currentReview);

  // Sync if AI diagnosis changes
  React.useEffect(() => {
    if (aiDiagnosis && !currentReview) {
      setFinalDiagnosis(aiDiagnosis.root_cause);
    }
  }, [aiDiagnosis, currentReview]);

  const handleSubmit = (selectedDecision) => {
    const dec = selectedDecision || decision;
    const orig = aiDiagnosis ? aiDiagnosis.root_cause : 'Unknown';
    onSubmitReview({
      decision: dec,
      original_diagnosis: orig,
      final_diagnosis: finalDiagnosis || orig,
      correction_reason: correctionReason,
      reviewer,
    });
    setSubmitted(true);
  };

  return (
    <div className="card-styled review-panel-card">
      <div className="section-title-row">
        <div className="title-with-badge">
          <h4>👤 Mandatory Human Review Gate (Layer 6 & 10)</h4>
          <span className="badge badge-warning">Safety Control Gate</span>
        </div>
        {currentReview && (
          <span className={`badge ${currentReview.decision === 'ACCEPTED' ? 'badge-success' : currentReview.decision === 'EDITED' ? 'badge-warning' : 'badge-danger'}`}>
            Decision: {currentReview.decision}
          </span>
        )}
      </div>

      <p className="review-intro">
        NetSage AI adheres to Responsible AI standards: AI recommendations are never automatically applied to the network simulator without explicit human approval.
      </p>

      {currentReview ? (
        <div className="current-review-summary">
          <div className="review-field">
            <strong>Decision:</strong> <span className="highlight-tag">{currentReview.decision}</span>
          </div>
          <div className="review-field">
            <strong>Approved Diagnosis:</strong> <span>{currentReview.final_diagnosis}</span>
          </div>
          {currentReview.original_diagnosis && currentReview.decision === 'EDITED' && (
            <div className="review-field">
              <strong>Original AI Diagnosis:</strong> <span className="diff-original">{currentReview.original_diagnosis}</span>
            </div>
          )}
          {currentReview.correction_reason && (
            <div className="review-field">
              <strong>Correction Reason / Rationale:</strong> <span>{currentReview.correction_reason}</span>
            </div>
          )}
          <div className="review-field">
            <strong>Reviewed By:</strong> <span>{currentReview.reviewer || 'Administrator'} at {new Date(currentReview.timestamp).toLocaleString()}</span>
          </div>
          <button onClick={() => setSubmitted(false)} className="btn btn-outline btn-sm mt-3">
            ✏️ Modify Human Review Decision
          </button>
        </div>
      ) : (
        <div className="review-form">
          <div className="form-group">
            <label>Final Accepted Diagnosis</label>
            <input
              type="text"
              value={finalDiagnosis}
              onChange={(e) => {
                setFinalDiagnosis(e.target.value);
                if (aiDiagnosis && e.target.value !== aiDiagnosis.root_cause) {
                  setDecision('EDITED');
                }
              }}
              className="text-input"
              placeholder="Confirm or correct the diagnosis..."
            />
          </div>

          <div className="form-group">
            <label>Correction Rationale / Review Notes (Required if Editing or Rejecting)</label>
            <textarea
              value={correctionReason}
              onChange={(e) => setCorrectionReason(e.target.value)}
              rows={3}
              className="text-input"
              placeholder="e.g. show vlan brief proved VLAN 30 was absent rather than ACL issue..."
            />
          </div>

          <div className="form-group">
            <label>Reviewer Name</label>
            <input
              type="text"
              value={reviewer}
              onChange={(e) => setReviewer(e.target.value)}
              className="text-input"
            />
          </div>

          <div className="review-action-buttons">
            <button
              type="button"
              onClick={() => {
                setDecision('ACCEPTED');
                handleSubmit('ACCEPTED');
              }}
              className="btn btn-success btn-lg"
            >
              ✅ ACCEPT Diagnosis
            </button>

            <button
              type="button"
              onClick={() => {
                setDecision('EDITED');
                handleSubmit('EDITED');
              }}
              className="btn btn-warning btn-lg"
            >
              ✏️ EDIT & Correct AI
            </button>

            <button
              type="button"
              onClick={() => {
                setDecision('REJECTED');
                handleSubmit('REJECTED');
              }}
              className="btn btn-danger btn-lg"
            >
              ❌ REJECT Recommendation
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
