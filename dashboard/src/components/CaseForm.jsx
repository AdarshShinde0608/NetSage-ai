import React, { useState } from 'react';

export default function CaseForm({ onSubmit, initialValues = {}, onSelectPreset, presetCases = [] }) {
  const [formData, setFormData] = useState({
    case_id: initialValues.case_id || `NET-${Math.floor(100 + Math.random() * 900)}`,
    category: initialValues.category || 'Routing',
    device: initialValues.device || 'R1',
    symptom: initialValues.symptom || '',
    topology: initialValues.topology || '',
    show_command: initialValues.show_command || 'show ip route',
    show_output: initialValues.show_output || '',
    severity: initialValues.severity || 'High',
    osi_layer: initialValues.osi_layer || 'Layer 3',
  });

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handlePresetChange = (e) => {
    const selectedId = e.target.value;
    if (!selectedId) return;
    const found = presetCases.find((c) => c.case_id === selectedId);
    if (found) {
      setFormData({
        case_id: found.case_id,
        category: found.category || 'Routing',
        device: found.device || 'R1',
        symptom: found.symptom || '',
        topology: found.topology || '',
        show_command: found.show_command || 'show running-config',
        show_output: found.show_output || '',
        severity: found.severity || 'High',
        osi_layer: found.osi_layer || 'Layer 3',
      });
      if (onSelectPreset) onSelectPreset(found);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    onSubmit(formData);
  };

  return (
    <form onSubmit={handleSubmit} className="case-form-card">
      <div className="card-header-styled">
        <h3>📝 New Troubleshooting Case (Input Layer)</h3>
        {presetCases.length > 0 && (
          <div className="preset-selector">
            <label>Load from 42-Case Library: </label>
            <select onChange={handlePresetChange} className="select-input">
              <option value="">-- Choose Prebuilt Case --</option>
              {presetCases.map((c) => (
                <option key={c.case_id} value={c.case_id}>
                  {c.case_id} — {c.category}: {c.symptom.substring(0, 45)}...
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      <div className="form-grid">
        <div className="form-group">
          <label>Case ID *</label>
          <input
            type="text"
            name="case_id"
            value={formData.case_id}
            onChange={handleChange}
            required
            className="text-input"
            placeholder="e.g. NET010"
          />
        </div>

        <div className="form-group">
          <label>Target Device *</label>
          <input
            type="text"
            name="device"
            value={formData.device}
            onChange={handleChange}
            required
            className="text-input"
            placeholder="e.g. R1, SW1, PC1"
          />
        </div>

        <div className="form-group">
          <label>Category</label>
          <select name="category" value={formData.category} onChange={handleChange} className="select-input">
            <option value="Routing">Routing</option>
            <option value="VLAN">VLAN / Switching</option>
            <option value="IP">IP / Subnetting</option>
            <option value="Gateway">Default Gateway</option>
            <option value="Interface">Interface / Physical</option>
            <option value="DHCP">DHCP</option>
            <option value="DNS">DNS</option>
            <option value="ACL">ACL / Security</option>
            <option value="NAT">NAT / PAT</option>
            <option value="Wireless">Wireless</option>
          </select>
        </div>

        <div className="form-group">
          <label>Severity</label>
          <select name="severity" value={formData.severity} onChange={handleChange} className="select-input">
            <option value="Low">Low</option>
            <option value="Medium">Medium</option>
            <option value="High">High</option>
            <option value="Critical">Critical</option>
          </select>
        </div>
      </div>

      <div className="form-group full-width">
        <label>Observed Symptom *</label>
        <input
          type="text"
          name="symptom"
          value={formData.symptom}
          onChange={handleChange}
          required
          className="text-input"
          placeholder="e.g. PC cannot reach remote server 192.168.30.10"
        />
      </div>

      <div className="form-group full-width">
        <label>Network Topology *</label>
        <input
          type="text"
          name="topology"
          value={formData.topology}
          onChange={handleChange}
          required
          className="text-input"
          placeholder="e.g. PC1(192.168.10.20) -> SW1 -> R1 -> R2 -> Server1(192.168.30.10)"
        />
      </div>

      <div className="form-group full-width">
        <label>Cisco CLI Show Command *</label>
        <input
          type="text"
          name="show_command"
          value={formData.show_command}
          onChange={handleChange}
          className="text-input"
          placeholder="e.g. show ip route, show ip int brief, show vlan brief"
        />
      </div>

      <div className="form-group full-width">
        <label>Raw Packet Tracer CLI Evidence Output *</label>
        <textarea
          name="show_output"
          value={formData.show_output}
          onChange={handleChange}
          required
          rows={6}
          className="code-textarea"
          placeholder="Paste actual command output copied from Packet Tracer CLI..."
        />
      </div>

      <div className="form-actions">
        <button type="submit" className="btn btn-primary btn-lg">
          🔍 Analyze Network (Run AI & Python)
        </button>
      </div>
    </form>
  );
}
