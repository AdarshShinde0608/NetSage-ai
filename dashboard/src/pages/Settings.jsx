import { useState, useEffect } from 'react';

export default function Settings() {
  const [apiKey, setApiKey] = useState('');
  const [model, setModel] = useState('gemini-2.5-flash');
  const [saved, setSaved] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState(null);

  useEffect(() => {
    setApiKey(localStorage.getItem('netsage_gemini_key') || '');
    setModel(localStorage.getItem('netsage_gemini_model') || 'gemini-2.5-flash');
  }, []);

  const saveSettings = () => {
    localStorage.setItem('netsage_gemini_key', apiKey.trim());
    localStorage.setItem('netsage_gemini_model', model);
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  const testConnection = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const res = await fetch('/api/suggest/commands', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ symptom: 'PC cannot ping gateway', topology_context: '' }),
      });
      const data = await res.json();
      if (data.commands && data.commands.length > 0) {
        setTestResult({ ok: true, msg: `Gemini responded! ${data.commands.length} commands suggested.` });
      } else if (data.error) {
        setTestResult({ ok: false, msg: `API error: ${data.error}` });
      } else {
        setTestResult({ ok: true, msg: 'Connection OK (fallback mode — check API key in .env)' });
      }
    } catch (e) {
      setTestResult({ ok: false, msg: `Connection failed: ${e.message}` });
    } finally {
      setTesting(false);
    }
  };

  const card = {
    background: 'var(--card-bg, #111827)',
    border: '1px solid rgba(255,255,255,0.08)',
    borderRadius: 12,
    padding: '24px 28px',
    marginBottom: 20,
  };

  return (
    <div className="page-container" style={{ maxWidth: 700 }}>
      <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 4 }}>⚙️ Settings</h2>
      <p style={{ color: '#94a3b8', fontSize: 13, marginBottom: 24 }}>
        Configure your Gemini API key and model preferences for NetSage AI.
      </p>

      {/* Gemini API Key */}
      <div style={card}>
        <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 6, color: '#06b6d4' }}>
          🔑 Gemini API Key
        </h3>
        <p style={{ fontSize: 12, color: '#94a3b8', marginBottom: 14, lineHeight: 1.6 }}>
          Required for AI-powered responses. Get a free key at{' '}
          <a href="https://aistudio.google.com/" target="_blank" rel="noreferrer" style={{ color: '#38bdf8' }}>
            aistudio.google.com
          </a>
          {' '}(free tier includes Gemini 2.5 Flash).
          <br />
          <strong style={{ color: '#f59e0b' }}>Note:</strong> For production, set{' '}
          <code style={{ background: 'rgba(255,255,255,0.08)', padding: '1px 6px', borderRadius: 4 }}>
            GEMINI_API_KEY=your-key
          </code>{' '}
          in your <code style={{ background: 'rgba(255,255,255,0.08)', padding: '1px 6px', borderRadius: 4 }}>.env</code> file.
        </p>
        <div style={{ display: 'flex', gap: 10 }}>
          <input
            className="text-input"
            type="password"
            placeholder="AIza... (paste your Gemini API key)"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            style={{ flex: 1, fontFamily: 'monospace', fontSize: 13 }}
          />
        </div>
      </div>

      {/* Model Selection */}
      <div style={card}>
        <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 6, color: '#06b6d4' }}>
          🤖 Gemini Model
        </h3>
        <p style={{ fontSize: 12, color: '#94a3b8', marginBottom: 14 }}>
          Choose the model for conversational AI and diagnosis generation.
        </p>
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
          {[
            { id: 'gemini-2.5-flash', label: 'Gemini 2.5 Flash', desc: 'Fast · Free tier · Recommended' },
            { id: 'gemini-2.5-pro', label: 'Gemini 2.5 Pro', desc: 'More accurate · Higher quota' },
            { id: 'gemini-2.0-flash', label: 'Gemini 2.0 Flash', desc: 'Older · Very fast' },
          ].map((m) => (
            <button
              key={m.id}
              onClick={() => setModel(m.id)}
              style={{
                background: model === m.id ? 'rgba(6,182,212,0.15)' : 'rgba(255,255,255,0.04)',
                border: `1px solid ${model === m.id ? '#06b6d4' : 'rgba(255,255,255,0.1)'}`,
                borderRadius: 10,
                padding: '10px 16px',
                color: model === m.id ? '#06b6d4' : '#94a3b8',
                cursor: 'pointer',
                textAlign: 'left',
              }}
            >
              <div style={{ fontWeight: 700, fontSize: 13 }}>{m.label}</div>
              <div style={{ fontSize: 11, marginTop: 2 }}>{m.desc}</div>
            </button>
          ))}
        </div>
      </div>

      {/* How to Set .env */}
      <div style={{ ...card, background: 'rgba(6,182,212,0.05)', border: '1px solid rgba(6,182,212,0.2)' }}>
        <h3 style={{ fontSize: 14, fontWeight: 700, marginBottom: 10, color: '#06b6d4' }}>
          📋 Quick Setup Guide
        </h3>
        <div style={{ fontSize: 12, color: '#cbd5e1', lineHeight: 1.8 }}>
          <p style={{ margin: '0 0 8px' }}>1. Open the project root folder in your terminal</p>
          <p style={{ margin: '0 0 8px' }}>2. Open (or create) the <code style={{ background: 'rgba(255,255,255,0.1)', padding: '1px 5px', borderRadius: 3 }}>.env</code> file</p>
          <p style={{ margin: '0 0 8px' }}>3. Add:</p>
          <pre style={{
            background: 'rgba(0,0,0,0.4)', borderRadius: 8, padding: '12px 16px',
            fontFamily: 'monospace', fontSize: 12, color: '#10b981', margin: '0 0 8px'
          }}>
{`GEMINI_API_KEY=AIzaYour-actual-key-here
GEMINI_MODEL=gemini-2.5-flash`}
          </pre>
          <p style={{ margin: 0 }}>4. Restart the backend: <code style={{ background: 'rgba(255,255,255,0.1)', padding: '1px 5px', borderRadius: 3 }}>python -m uvicorn backend.main:app --reload --port 3001</code></p>
        </div>
      </div>

      {/* Actions */}
      <div style={{ display: 'flex', gap: 12, alignItems: 'center', flexWrap: 'wrap' }}>
        <button
          className="btn btn-primary"
          onClick={saveSettings}
          style={{ padding: '10px 28px', fontWeight: 700 }}
        >
          {saved ? '✓ Saved!' : '💾 Save Settings'}
        </button>
        <button
          className="btn btn-secondary"
          onClick={testConnection}
          disabled={testing}
          style={{ padding: '10px 20px' }}
        >
          {testing ? '⏳ Testing...' : '🔌 Test AI Connection'}
        </button>

        {testResult && (
          <span style={{
            fontSize: 13,
            color: testResult.ok ? '#10b981' : '#f43f5e',
            background: testResult.ok ? 'rgba(16,185,129,0.1)' : 'rgba(244,63,94,0.1)',
            padding: '6px 12px',
            borderRadius: 8,
            border: `1px solid ${testResult.ok ? 'rgba(16,185,129,0.3)' : 'rgba(244,63,94,0.3)'}`,
          }}>
            {testResult.ok ? '✅' : '❌'} {testResult.msg}
          </span>
        )}
      </div>
    </div>
  );
}
