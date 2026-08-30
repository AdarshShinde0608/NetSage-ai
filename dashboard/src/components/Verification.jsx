import React, { useState } from 'react';

export default function Verification({ caseId, verificationData, expectedFix, expectedVerifyCmd, onVerify }) {
  const [pingPass, setPingPass] = useState(true);
  const [routePresent, setRoutePresent] = useState(true);
  const [interfaceUp, setInterfaceUp] = useState(true);
  const [testOutput, setTestOutput] = useState('');
  const [notes, setNotes] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    onVerify({
      tests: {
        ping: pingPass ? 'PASS' : 'FAIL',
        route_present: routePresent,
        interface_status: interfaceUp ? 'UP' : 'DOWN',
        network_status: pingPass && routePresent && interfaceUp ? 'RESOLVED' : 'UNRESOLVED',
      },
      test_output: testOutput,
      notes: notes || 'Fix verified in Cisco Packet Tracer simulation environment.',
    });
  };

  return (
    <div className="card-styled verification-card">
      <div className="section-title-row">
        <div className="title-with-badge">
          <h4>✅ Apply Fix & Verification Engine (Layer 7 & 11)</h4>
          {verificationData && (
            <span className={`badge ${verificationData.result === 'PASS' ? 'badge-success' : 'badge-danger'}`}>
              Result: {verificationData.result} ({verificationData.status})
            </span>
          )}
        </div>
      </div>

      <div className="fix-guidance-box">
        <h5>🛠️ Instructions for Simulator Administrator:</h5>
        <p>1. Open Cisco Packet Tracer and apply the approved configuration fix:</p>
        <div className="command-snippet">
          <code>{expectedFix || 'Apply approved configuration command'}</code>
        </div>
        <p>2. Execute verification test in Packet Tracer CLI:</p>
        <div className="command-snippet">
          <code>{expectedVerifyCmd || 'ping <destination-ip> / show ip route'}</code>
        </div>
      </div>

      {verificationData ? (
        <div className="verification-result-box">
          <div className="result-header">
            <span className="result-icon">{verificationData.result === 'PASS' ? '🎉' : '❌'}</span>
            <div>
              <h5>Post-Fix Verification Confirmed</h5>
              <p className="status-sub">
                Status: <strong>{verificationData.status}</strong> — Recorded at {new Date(verificationData.timestamp).toLocaleTimeString()}
              </p>
            </div>
          </div>

          <div className="test-breakdown-grid">
            {verificationData.tests && Object.entries(verificationData.tests).map(([k, v]) => (
              <div key={k} className="test-item">
                <span className="test-key">{k.replace('_', ' ').toUpperCase()}:</span>
                <span className={`test-val ${v === 'PASS' || v === 'UP' || v === true || v === 'RESOLVED' ? 'val-pass' : 'val-fail'}`}>
                  {String(v)}
                </span>
              </div>
            ))}
          </div>

          {verificationData.notes && (
            <p className="ver-notes"><strong>Notes:</strong> {verificationData.notes}</p>
          )}
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="verification-form">
          <div className="form-group-checkboxes">
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={pingPass}
                onChange={(e) => setPingPass(e.target.checked)}
              />
              <span>Connectivity Ping Test: <strong>PASS (100% Success Rate)</strong></span>
            </label>

            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={routePresent}
                onChange={(e) => setRoutePresent(e.target.checked)}
              />
              <span>Routing / VLAN Table Entry: <strong>Present & Active</strong></span>
            </label>

            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={interfaceUp}
                onChange={(e) => setInterfaceUp(e.target.checked)}
              />
              <span>Interface Status: <strong>UP / UP (Line Protocol Up)</strong></span>
            </label>
          </div>

          <div className="form-group">
            <label>Packet Tracer Verification Command Output (e.g. Ping or show output)</label>
            <textarea
              value={testOutput}
              onChange={(e) => setTestOutput(e.target.value)}
              rows={3}
              className="code-textarea"
              placeholder="Sending 5, 100-byte ICMP Echos to 192.168.30.10, timeout is 2 seconds: !!!!! Success rate is 100 percent"
            />
          </div>

          <button type="submit" className="btn btn-primary btn-lg">
            🔒 Confirm Fix & Close Case
          </button>
        </form>
      )}
    </div>
  );
}
