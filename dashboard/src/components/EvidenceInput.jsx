import React, { useState } from 'react';

export default function EvidenceInput({ evidenceList = [], rawOutput = '', onAddEvidence, device = 'R1' }) {
  const [newCmd, setNewCmd] = useState('show ip route');
  const [newOutput, setNewOutput] = useState('');
  const [isAdding, setIsAdding] = useState(false);

  const handleAdd = (e) => {
    e.preventDefault();
    if (!newOutput.trim()) return;
    onAddEvidence({
      device,
      command: newCmd,
      output: newOutput,
    });
    setNewOutput('');
    setIsAdding(false);
  };

  return (
    <div className="card-styled evidence-section">
      <div className="section-title-row">
        <h4>📄 Evidence Collection & Normalization (Layer 2 & 3)</h4>
        <button
          type="button"
          onClick={() => setIsAdding(!isAdding)}
          className="btn btn-outline btn-sm"
        >
          {isAdding ? 'Cancel' : '+ Append New Show Evidence'}
        </button>
      </div>

      {isAdding && (
        <form onSubmit={handleAdd} className="append-evidence-form">
          <div className="form-group">
            <label>Cisco Show Command</label>
            <input
              type="text"
              value={newCmd}
              onChange={(e) => setNewCmd(e.target.value)}
              className="text-input"
              placeholder="e.g. show ip interface brief"
            />
          </div>
          <div className="form-group">
            <label>CLI Command Output</label>
            <textarea
              value={newOutput}
              onChange={(e) => setNewOutput(e.target.value)}
              rows={4}
              className="code-textarea"
              placeholder="Paste additional CLI output here..."
            />
          </div>
          <button type="submit" className="btn btn-primary btn-sm">
            Save & Normalize Evidence
          </button>
        </form>
      )}

      <div className="evidence-display-box">
        <div className="evidence-header">
          <span className="badge badge-neutral">Device: {device}</span>
          <span className="badge badge-info">Raw Packet Tracer CLI Output</span>
        </div>
        <pre className="cli-terminal-window">{rawOutput || 'No raw evidence loaded.'}</pre>
      </div>

      {evidenceList.length > 0 && (
        <div className="normalized-records-box">
          <h5>Normalized Evidence Objects ({evidenceList.length})</h5>
          <div className="normalized-list">
            {evidenceList.map((ev, idx) => (
              <div key={idx} className="normalized-item">
                <span className="ev-command">{ev.command || 'show command'}</span>
                <span className="ev-time">{ev.created_at ? new Date(ev.created_at).toLocaleTimeString() : 'Current'}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
