import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { casesApi } from '../services/api';
import EvidenceInput from '../components/EvidenceInput';
import PythonFindings from '../components/PythonFindings';
import AIDiagnosis from '../components/AIDiagnosis';
import Comparison from '../components/Comparison';
import ReviewPanel from '../components/ReviewPanel';
import Verification from '../components/Verification';

export default function CaseDetail() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [caseData, setCaseData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [rulesLoading, setRulesLoading] = useState(false);
  const [aiLoading, setAiLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetchCase = () => {
    setLoading(true);
    casesApi.get(id)
      .then((data) => {
        setCaseData(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error(err);
        setError(err.message || 'Error loading case details');
        setLoading(false);
      });
  };

  useEffect(() => {
    fetchCase();
  }, [id]);

  const handleRunRules = async () => {
    setRulesLoading(true);
    try {
      await casesApi.runRules(id);
      fetchCase();
    } catch (err) {
      alert(`Error running rules: ${err.message}`);
    } finally {
      setRulesLoading(false);
    }
  };

  const handleRunDiagnosis = async () => {
    setAiLoading(true);
    try {
      await casesApi.diagnose(id);
      fetchCase();
    } catch (err) {
      alert(`Error running AI diagnosis: ${err.message}`);
    } finally {
      setAiLoading(false);
    }
  };

  const handleAddEvidence = async (newEv) => {
    try {
      await casesApi.submitEvidence(id, newEv);
      fetchCase();
    } catch (err) {
      alert(`Error adding evidence: ${err.message}`);
    }
  };

  const handleSubmitReview = async (reviewBody) => {
    try {
      await casesApi.submitReview(id, reviewBody);
      fetchCase();
    } catch (err) {
      alert(`Error submitting human review: ${err.message}`);
    }
  };

  const handleVerify = async (verifyBody) => {
    try {
      await casesApi.verify(id, verifyBody);
      fetchCase();
    } catch (err) {
      alert(`Error verifying fix: ${err.message}`);
    }
  };

  if (loading) {
    return (
      <div className="loading-center">
        <div className="spinner" />
        <span>Loading Case {id} data…</span>
      </div>
    );
  }

  if (error || !caseData) {
    return (
      <div className="page-container">
        <div className="alert-box alert-danger">
          <h4>Case Not Found</h4>
          <p>{error || `Case ${id} could not be loaded.`}</p>
          <button onClick={() => navigate('/cases')} className="btn btn-outline btn-sm mt-3">
            ← Return to Cases
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="page-container">
      {/* Header */}
      <div className="page-header">
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 6 }}>
            <h1 className="page-title">{caseData.case_id}</h1>
            <span className={`badge ${caseData.status === 'RESOLVED' ? 'badge-success' : caseData.status === 'REVIEWED' ? 'badge-info' : 'badge-warning'}`}>
              {caseData.status}
            </span>
            <span className="badge badge-neutral">{caseData.category}</span>
            <span className={`badge ${caseData.severity === 'High' || caseData.severity === 'Critical' ? 'badge-danger' : 'badge-neutral'}`}>
              {caseData.severity} Severity
            </span>
          </div>
          <p className="page-subtitle">Target Device: <strong>{caseData.device || 'R1'}</strong> | Layer: {caseData.osi_layer || 'Layer 3'}</p>
        </div>

        <div style={{ display: 'flex', gap: 8 }}>
          <button onClick={handleRunDiagnosis} className="btn btn-primary" disabled={aiLoading}>
            {aiLoading ? 'Analyzing...' : '✨ Run AI & Python Diagnostics'}
          </button>
          <button onClick={() => navigate('/cases')} className="btn btn-outline">
            ← Back to List
          </button>
        </div>
      </div>

      {/* Case Overview Box */}
      <div className="card-styled case-overview-box">
        <div className="overview-row">
          <div className="overview-item">
            <span className="ov-label">🚨 Symptom:</span>
            <span className="ov-val">{caseData.symptom}</span>
          </div>
          <div className="overview-item">
            <span className="ov-label">🌐 Topology:</span>
            <span className="ov-val code-font">{caseData.topology}</span>
          </div>
        </div>
      </div>

      {/* Stage 1: Evidence Input */}
      <div style={{ marginTop: 24 }}>
        <EvidenceInput
          device={caseData.device || 'R1'}
          rawOutput={caseData.show_output || ''}
          evidenceList={caseData.evidence || []}
          onAddEvidence={handleAddEvidence}
        />
      </div>

      {/* Stage 2: Parallel Diagnostic Paths (Python Rule Engine & AI Diagnosis) */}
      <div className="parallel-diagnostics-grid" style={{ marginTop: 24 }}>
        <PythonFindings
          findings={caseData.python_findings || []}
          onRunRules={handleRunRules}
          loading={rulesLoading}
        />

        <AIDiagnosis
          diagnosis={caseData.ai_diagnosis}
          onDiagnose={handleRunDiagnosis}
          loading={aiLoading}
        />
      </div>

      {/* Stage 3: Comparison Matrix */}
      {caseData.comparison && (
        <div style={{ marginTop: 24 }}>
          <Comparison comparison={caseData.comparison} />
        </div>
      )}

      {/* Stage 4: Mandatory Human Review Gate */}
      <div style={{ marginTop: 24 }}>
        <ReviewPanel
          caseId={caseData.case_id}
          aiDiagnosis={caseData.ai_diagnosis}
          currentReview={caseData.review}
          onSubmitReview={handleSubmitReview}
        />
      </div>

      {/* Stage 5: Apply Fix & Verification */}
      <div style={{ marginTop: 24 }}>
        <Verification
          caseId={caseData.case_id}
          verificationData={caseData.verification}
          expectedFix={caseData.expected_fix}
          expectedVerifyCmd={caseData.verification_command}
          onVerify={handleVerify}
        />
      </div>

      {/* Stage 6: Audit Trail */}
      {caseData.audit_logs?.length > 0 && (
        <div className="card-styled" style={{ marginTop: 24 }}>
          <h4>📜 Case Audit History (Responsible AI Trail)</h4>
          <div className="activity-list">
            {caseData.audit_logs.map((log) => (
              <div key={log.log_id} className="activity-item">
                <span className="activity-tag">{log.event_type}</span>
                <span className="activity-case">{log.actor}</span>
                <span className="activity-details">{log.details}</span>
                <span className="activity-time">{new Date(log.timestamp).toLocaleTimeString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
