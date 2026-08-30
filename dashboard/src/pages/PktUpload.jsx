import { useState } from 'react';
import { pktApi } from '../api/client';
import FormattedMessage from '../components/FormattedMessage';

export default function PktUpload() {
  const [file, setFile] = useState(null);
  const [symptom, setSymptom] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [remediating, setRemediating] = useState(false);
  const [downloadingScript, setDownloadingScript] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [remediated, setRemediated] = useState(false);

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setError('');
      setResult(null);
      setRemediated(false);
    }
  };

  const handleAnalyze = async () => {
    if (!file) return setError('Please select a Packet Tracer (.pkt) file to upload.');
    setAnalyzing(true);
    setError('');
    setResult(null);
    setRemediated(false);
    try {
      const formData = new FormData();
      formData.append('pkt_file', file);
      if (symptom) formData.append('symptom', symptom);
      const res = await pktApi.analyze(formData);
      setResult(res);
    } catch (e) {
      setError(e.message || 'Failed to analyze .pkt file');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleRemediate = async () => {
    if (!file || !result) return;
    setRemediating(true);
    setError('');
    try {
      const formData = new FormData();
      formData.append('pkt_file', file);
      const fixSteps = result.diagnosis?.fix_steps || [];
      formData.append('fix_steps', JSON.stringify(fixSteps));
      const blob = await pktApi.remediate(formData);
      const url = window.URL.createObjectURL(new Blob([blob]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', (file.name || 'network.pkt').replace(/\.pkt$/i, '') + '_fixed.pkt');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      setRemediated(true);
    } catch (e) {
      setError(e.message || 'Failed to remediate .pkt file');
    } finally {
      setRemediating(false);
    }
  };

  const handleDownloadScript = async () => {
    if (!result) return;
    setDownloadingScript(true);
    try {
      const fixSteps = result.diagnosis?.fix_steps || [];
      const blob = await pktApi.downloadScript(fixSteps);
      const url = window.URL.createObjectURL(new Blob([blob], { type: 'text/plain' }));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'solution_script.cfg');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (e) {
      setError(e.message || 'Failed to download solution script');
    } finally {
      setDownloadingScript(false);
    }
  };

  const overview = result?.file_overview || {};
  const failedRules = result?.python_result?.findings?.filter(f => f.status === 'FAIL') || [];
  const fixSteps = result?.diagnosis?.fix_steps || [];
  const evidence = result?.diagnosis?.evidence || [];
  const interfaces = result?.interfaces || [];
  const routes = result?.routes || [];
  const vlans = result?.vlans || [];
  const dhcpPools = result?.dhcp_pools || [];
  const shutdownIfaces = result?.shutdown_interfaces || [];

  return (
    <div className="animate-fade-in">
      <div className="page-header">
        <h1 className="page-title">📦 Packet Tracer File Analyzer & AI Troubleshooter</h1>
        <p className="page-subtitle">Upload a Cisco Packet Tracer (.pkt / .pkz) file for deep device extraction, AI root cause diagnosis, and automated configuration fix generation</p>
      </div>

      {/* Upload Panel */}
      <div className="card" style={{ marginBottom: 32 }}>
        <div className="section-title" style={{ marginBottom: 16 }}>📁 Upload Packet Tracer Scenario File</div>
        
        <div className="form-group">
          <div className="form-label">Select .pkt, .pkz, or .pka File</div>
          <input
            id="pkt-file-input"
            type="file"
            accept=".pkt,.pkz,.pka"
            onChange={handleFileChange}
            className="form-input"
            style={{ padding: '10px 14px' }}
          />
          {file && (
            <div style={{ marginTop: 8, fontSize: 13, color: 'var(--accent-cyan)' }}>
              Selected: <strong>{file.name}</strong> ({Math.round(file.size / 1024)} KB)
            </div>
          )}
        </div>

        <div className="form-group">
          <div className="form-label">Describe Your Problem (Optional but Recommended)</div>
          <input
            className="form-input"
            placeholder="e.g. PC1 cannot ping Server, OSPF neighbors not forming, VLAN traffic not passing..."
            value={symptom}
            onChange={(e) => setSymptom(e.target.value)}
          />
          <div style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 4 }}>
            Describing your problem helps AI give targeted fix steps even for binary-encoded .pkt files
          </div>
        </div>

        {error && <div className="alert alert-danger">⚠ {error}</div>}

        <button
          id="analyze-pkt-btn"
          className="btn btn-primary"
          onClick={handleAnalyze}
          disabled={analyzing || !file}
        >
          {analyzing ? (
            <>
              <div className="spinner" style={{ width: 16, height: 16, borderWidth: 2 }} />
              Extracting & Analyzing Packet Tracer File…
            </>
          ) : '🔍 Analyze .pkt File with AI'}
        </button>
      </div>

      {/* Results */}
      {result && (
        <div className="animate-fade-in">

          {/* Parse Warning if binary not fully decoded */}
          {!result.actually_parsed && (
            <div className="alert" style={{ background: 'rgba(245,158,11,0.12)', border: '1px solid rgba(245,158,11,0.4)', borderRadius: 'var(--radius-sm)', padding: '14px 18px', marginBottom: 20 }}>
              <div style={{ fontWeight: 700, color: '#f59e0b', marginBottom: 4 }}>⚠ Binary .pkt File — Limited Text Extraction</div>
              <div style={{ fontSize: 13 }}>
                Cisco Packet Tracer .pkt files use a proprietary binary format. Your file's device configuration text could not be fully decoded.<br/>
                <strong>AI diagnosis is still generated based on your problem description and available evidence.</strong><br/>
                For deeper analysis: In Packet Tracer, use <em>File → Save As</em> and choose <em>.pkz</em> format, which is ZIP-based and fully parseable.
              </div>
            </div>
          )}

          {/* File Overview Header */}
          <div className="card" style={{ marginBottom: 24, borderLeft: '4px solid var(--accent-blue)' }}>
            <div className="section-header">
              <div>
                <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent-blue)', fontWeight: 700, fontSize: 13 }}>
                  CASE: {result.case_id} | Model: {result.model_used}
                </span>
                <h2 style={{ fontSize: 20, fontWeight: 800, marginTop: 4, color: 'var(--text-primary)' }}>
                  📄 {result.filename}
                </h2>
              </div>
              <span className={`badge badge-${(result.comparison?.status || 'pending').toLowerCase()}`}>
                {result.comparison?.status || 'ANALYZED'}
              </span>
            </div>

            {/* Stat Grid */}
            <div className="stat-grid" style={{ marginTop: 20 }}>
              <div className="stat-card" style={{ '--accent-color': '#3b82f6', padding: 14 }}>
                <div className="stat-label">Devices Found</div>
                <div className="stat-value" style={{ fontSize: 28 }}>{overview.device_count || result.hostnames?.length || 0}</div>
                <div className="stat-sub">{result.hostnames?.join(', ') || (result.actually_parsed ? 'None extracted' : 'Binary not decoded')}</div>
              </div>
              <div className="stat-card" style={{ '--accent-color': '#06b6d4', padding: 14 }}>
                <div className="stat-label">Subnets</div>
                <div className="stat-value" style={{ fontSize: 24 }}>{overview.subnets_discovered?.length || 0}</div>
                <div className="stat-sub">{overview.subnets_discovered?.join(', ') || 'None found'}</div>
              </div>
              <div className="stat-card" style={{ '--accent-color': '#10b981', padding: 14 }}>
                <div className="stat-label">Static Routes</div>
                <div className="stat-value" style={{ fontSize: 28 }}>{overview.static_routes_count ?? 0}</div>
                <div className="stat-sub">{overview.static_routes_count > 0 ? `${overview.routing_protocols?.join(', ') || 'Static'}` : 'No routes configured'}</div>
              </div>
              <div className="stat-card" style={{ '--accent-color': shutdownIfaces.length > 0 ? '#ef4444' : '#8b5cf6', padding: 14 }}>
                <div className="stat-label">Interfaces Down</div>
                <div className="stat-value" style={{ fontSize: 28, color: shutdownIfaces.length > 0 ? 'var(--accent-red)' : undefined }}>
                  {shutdownIfaces.length}
                </div>
                <div className="stat-sub">{shutdownIfaces.length > 0 ? shutdownIfaces.join(', ') : 'All interfaces up'}</div>
              </div>
              {vlans.length > 0 && (
                <div className="stat-card" style={{ '--accent-color': '#f59e0b', padding: 14 }}>
                  <div className="stat-label">VLANs</div>
                  <div className="stat-value" style={{ fontSize: 24 }}>{vlans.length}</div>
                  <div className="stat-sub">IDs: {vlans.join(', ')}</div>
                </div>
              )}
              {dhcpPools.length > 0 && (
                <div className="stat-card" style={{ '--accent-color': '#ec4899', padding: 14 }}>
                  <div className="stat-label">DHCP Pools</div>
                  <div className="stat-value" style={{ fontSize: 24 }}>{dhcpPools.length}</div>
                  <div className="stat-sub">{dhcpPools.map(p => p.pool).join(', ')}</div>
                </div>
              )}
            </div>
          </div>

          {/* Device Architecture Cards */}
          {overview.devices?.length > 0 && (
            <div className="card" style={{ marginBottom: 24 }}>
              <div className="section-title" style={{ marginBottom: 16 }}>🖥 Discovered Device Architecture</div>
              <div className="grid-3">
                {overview.devices.map((dev, idx) => (
                  <div key={idx} style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border)', borderRadius: 'var(--radius-sm)', padding: 16 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                      <span style={{ fontWeight: 700, color: 'var(--accent-cyan)' }}>{dev.name}</span>
                      <span className="badge badge-pending" style={{ fontSize: 10 }}>{dev.type}</span>
                    </div>
                    <div style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.7 }}>
                      <div><strong>IP:</strong> {dev.ip}</div>
                      <div><strong>Mask:</strong> {dev.mask}</div>
                      <div><strong>Gateway:</strong> {dev.gateway}</div>
                      <div><strong>Interfaces:</strong> {dev.interfaces_count || '?'}</div>
                    </div>
                    <div style={{ fontSize: 12, marginTop: 8, color: dev.status.includes('Warning') ? 'var(--accent-red)' : 'var(--accent-green)' }}>
                      {dev.status}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Interface Table */}
          {interfaces.length > 0 && (
            <div className="card" style={{ marginBottom: 24 }}>
              <div className="section-title" style={{ marginBottom: 12 }}>🔌 Interface Configuration Table</div>
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12, fontFamily: 'var(--font-mono)' }}>
                  <thead>
                    <tr style={{ borderBottom: '2px solid var(--border)' }}>
                      <th style={{ padding: '8px 12px', textAlign: 'left', color: 'var(--text-secondary)' }}>Interface</th>
                      <th style={{ padding: '8px 12px', textAlign: 'left', color: 'var(--text-secondary)' }}>IP Address</th>
                      <th style={{ padding: '8px 12px', textAlign: 'left', color: 'var(--text-secondary)' }}>Subnet Mask</th>
                      <th style={{ padding: '8px 12px', textAlign: 'left', color: 'var(--text-secondary)' }}>Status</th>
                      <th style={{ padding: '8px 12px', textAlign: 'left', color: 'var(--text-secondary)' }}>Protocol</th>
                    </tr>
                  </thead>
                  <tbody>
                    {interfaces.map((iface, i) => (
                      <tr key={i} style={{ borderBottom: '1px solid var(--border)', background: i % 2 === 0 ? 'transparent' : 'rgba(255,255,255,0.02)' }}>
                        <td style={{ padding: '8px 12px', color: 'var(--accent-cyan)' }}>{iface.name}</td>
                        <td style={{ padding: '8px 12px', color: 'var(--text-primary)' }}>{iface.ip}</td>
                        <td style={{ padding: '8px 12px', color: 'var(--text-secondary)' }}>{iface.mask}</td>
                        <td style={{ padding: '8px 12px', color: iface.status === 'up' ? 'var(--accent-green)' : 'var(--accent-red)' }}>
                          {iface.status}
                        </td>
                        <td style={{ padding: '8px 12px', color: iface.protocol === 'up' ? 'var(--accent-green)' : 'var(--accent-red)' }}>
                          {iface.protocol}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Extracted Config + Rule Engine */}
          <div className="grid-2" style={{ marginBottom: 24 }}>
            <div className="card">
              <div className="section-title" style={{ marginBottom: 12 }}>💻 Extracted Device Evidence</div>
              <div className="code-block" style={{ maxHeight: 320, overflowY: 'auto', fontSize: 11 }}>
                {result.show_output || 'No text extracted from binary.'}
              </div>
            </div>
            <div className="card">
              <div className="section-title" style={{ marginBottom: 12 }}>🐍 Python Rule Engine Findings</div>
              {failedRules.length === 0 ? (
                <div className="alert alert-success">✓ Rule engine detected no configuration violations.</div>
              ) : (
                <ul className="findings-list">
                  {failedRules.map((f, i) => (
                    <li key={i} className="finding-item fail">
                      <span>🔴</span>
                      <div>
                        <div style={{ fontWeight: 600, fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--accent-red)' }}>{f.rule}</div>
                        <div style={{ fontSize: 13 }}>{f.finding}</div>
                      </div>
                    </li>
                  ))}
                </ul>
              )}

              {routes.length > 0 && (
                <div style={{ marginTop: 16 }}>
                  <div className="form-label" style={{ marginBottom: 8 }}>ROUTING TABLE</div>
                  {routes.map((r, i) => (
                    <div key={i} style={{ fontFamily: 'var(--font-mono)', fontSize: 11, color: 'var(--accent-green)', marginBottom: 4 }}>
                      S {r.network}/{r.netmask} via {r.next_hop}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* AI Diagnosis & Solution */}
          <div className="card" style={{ marginBottom: 24 }}>
            <div className="section-header" style={{ marginBottom: 16 }}>
              <div className="section-title">🤖 AI Root Cause Diagnosis & Solution Plan</div>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <span className="badge badge-high">{result.diagnosis?.severity || 'Medium'}</span>
                <span style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                  Confidence: {result.diagnosis?.confidence ? `${Math.round(result.diagnosis.confidence * 100)}%` : '—'}
                </span>
              </div>
            </div>

            {/* Root Cause */}
            <div style={{ background: 'rgba(59,130,246,0.08)', border: '1px solid rgba(59,130,246,0.2)', borderRadius: 'var(--radius-sm)', padding: 16, marginBottom: 16 }}>
              <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 4, fontWeight: 700, textTransform: 'uppercase', letterSpacing: 1 }}>ROOT CAUSE IDENTIFIED</div>
              <div style={{ fontSize: 16, fontWeight: 700, color: 'var(--accent-cyan)' }}>
                {result.diagnosis?.root_cause || 'No fault identified'}
              </div>
              {result.diagnosis?.osi_layer && (
                <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 4 }}>
                  OSI Layer: {result.diagnosis.osi_layer}
                </div>
              )}
            </div>

            {/* Evidence & Fix Steps side by side */}
            <div className="grid-2" style={{ marginBottom: 20 }}>
              <div>
                <div className="form-label">📌 CITED EVIDENCE</div>
                <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
                  {evidence.length > 0 ? evidence.map((ev, i) => (
                    <li key={i} style={{ fontSize: 12, color: 'var(--text-secondary)', marginBottom: 6, display: 'flex', gap: 8 }}>
                      <span style={{ color: 'var(--accent-blue)' }}>▸</span>
                      <span>{ev}</span>
                    </li>
                  )) : <li style={{ fontSize: 12, color: 'var(--text-muted)' }}>No specific evidence cited</li>}
                </ul>
              </div>
              <div>
                <div className="form-label">🔧 SOLUTION STEPS</div>
                {fixSteps.length > 0 ? fixSteps.map((step, i) => (
                  <div key={i} style={{ display: 'flex', gap: 10, marginBottom: 10 }}>
                    <span style={{ color: 'var(--accent-blue)', fontWeight: 700, minWidth: 20 }}>{i + 1}.</span>
                    <div style={{ fontFamily: 'var(--font-mono)', fontSize: 12, color: 'var(--accent-green)', background: 'rgba(16,185,129,0.08)', border: '1px solid rgba(16,185,129,0.2)', borderRadius: 4, padding: '4px 8px', flex: 1 }}>
                      {step}
                    </div>
                  </div>
                )) : <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>No specific fix steps generated</div>}
              </div>
            </div>

            {/* Reasoning Summary */}
            {result.diagnosis?.reasoning_summary && (
              <div style={{ background: 'var(--bg-secondary)', borderRadius: 'var(--radius-sm)', padding: 14, marginBottom: 16 }}>
                <div className="form-label" style={{ marginBottom: 6 }}>AI REASONING</div>
                <FormattedMessage content={result.diagnosis.reasoning_summary} />
              </div>
            )}

            <div className="divider" />

            {/* Download Action Buttons */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 16, paddingTop: 8 }}>
              <div>
                <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}>⚡ Download Solution for Cisco Packet Tracer</div>
                <div style={{ fontSize: 12, color: 'var(--text-secondary)', marginTop: 2 }}>
                  Get a Cisco IOS CLI script or a patched .pkt file with fixes applied
                </div>
              </div>
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                <button className="btn btn-ghost" onClick={handleDownloadScript} disabled={downloadingScript || fixSteps.length === 0}>
                  {downloadingScript ? 'Generating…' : '📥 Solution Script (.cfg)'}
                </button>
                <button id="remediate-pkt-btn" className="btn btn-success" onClick={handleRemediate} disabled={remediating}>
                  {remediating ? 'Processing…' : '⚡ Download Fixed .pkt File'}
                </button>
              </div>
            </div>

            {remediated && (
              <div className="alert alert-success" style={{ marginTop: 16 }}>
                ✅ Remediated .pkt file downloaded! Open it in Cisco Packet Tracer.
              </div>
            )}
          </div>

          {/* DHCP Pools detail */}
          {dhcpPools.length > 0 && (
            <div className="card" style={{ marginBottom: 24 }}>
              <div className="section-title" style={{ marginBottom: 12 }}>🏠 DHCP Pool Configuration</div>
              <div className="grid-2">
                {dhcpPools.map((pool, i) => (
                  <div key={i} style={{ background: 'var(--bg-secondary)', border: '1px solid var(--border)', borderRadius: 'var(--radius-sm)', padding: 14 }}>
                    <div style={{ fontWeight: 700, color: 'var(--accent-cyan)', marginBottom: 8 }}>Pool: {pool.pool}</div>
                    <div style={{ fontSize: 12, color: 'var(--text-secondary)', lineHeight: 1.8 }}>
                      <div><strong>Network:</strong> {pool.network} {pool.mask}</div>
                      <div><strong>Default Router:</strong> {pool.gateway}</div>
                      <div><strong>DNS Server:</strong> {pool.dns}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
