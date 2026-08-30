import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { casesApi } from '../services/api';
import CaseForm from '../components/CaseForm';

export default function NewCase() {
  const [presetCases, setPresetCases] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    casesApi.list({ limit: 100 })
      .then((res) => {
        if (res.cases) setPresetCases(res.cases);
      })
      .catch(console.error);
  }, []);

  const handleCreateAndAnalyze = async (formData) => {
    setLoading(true);
    setError(null);
    try {
      // 1. Create or update case
      await casesApi.create(formData);

      // 2. Submit evidence if present
      if (formData.show_output) {
        await casesApi.submitEvidence(formData.case_id, {
          device: formData.device,
          command: formData.show_command,
          output: formData.show_output,
        });
      }

      // 3. Trigger parallel diagnosis
      await casesApi.diagnose(formData.case_id);

      // 4. Navigate to interactive case lifecycle
      navigate(`/cases/${formData.case_id}`);
    } catch (err) {
      console.error(err);
      setError(err.message || 'Failed to create case');
      setLoading(false);
    }
  };

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1 className="page-title">New Troubleshooting Case</h1>
          <p className="page-subtitle">
            Layer 2 Input Collection: Submit Cisco Packet Tracer symptoms, topology, and CLI evidence.
          </p>
        </div>
      </div>

      {error && <div className="alert-box alert-danger">{error}</div>}

      {loading ? (
        <div className="card-styled loading-box">
          <div className="spinner" />
          <p>🚀 Processing Case, Running Deterministic Python Rules & Gemini AI Diagnosis...</p>
        </div>
      ) : (
        <CaseForm
          onSubmit={handleCreateAndAnalyze}
          presetCases={presetCases}
          onSelectPreset={(c) => console.log('Selected preset', c.case_id)}
        />
      )}
    </div>
  );
}
