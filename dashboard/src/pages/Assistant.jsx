import React, { useState, useRef, useEffect, useCallback } from 'react';
import { chatApi } from '../services/api';
import FormattedMessage from '../components/FormattedMessage';

/* ─── Available Gemini Models ─────────────────────────────────────────────── */
const GEMINI_MODELS = [
  { id: 'gemini-3.5-flash', label: 'Gemini 3.5 Flash', badge: 'Recommended', speed: '⚡ Ultra Fast', desc: 'Optimal balance of reasoning and response speed' },
  { id: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash-Lite', badge: 'Lightweight', speed: '⚡⚡ Instant', desc: 'Minimal latency for quick commands & answers' },
  { id: 'gemini-3.1-flash-lite', label: 'Gemini 3.1 Flash-Lite', badge: 'Preview', speed: '⚡ Fast', desc: 'Next-gen flash architecture preview' },
  { id: 'gemini-3-flash-preview', label: 'Gemini 3.0 Flash', badge: 'Stable', speed: '⚡ Fast', desc: 'Standard reliable CCNA reasoning' },
  { id: 'gemini-3.7-flash', label: 'Gemini 3.7 Flash', badge: 'Next-Gen', speed: '🧠 Advanced', desc: 'Deep multi-layer packet reasoning' },
  { id: 'gemini-3.6-flash', label: 'Gemini 3.6 Flash', badge: 'Pro-grade', speed: '🧠 High Demand', desc: 'Complex multi-hop routing analysis' },
];

/* ─── Quick-start prompts by category (Codefronts style) ───────────────────── */
const QUICK_STARTS = [
  { cat: 'Topology', icon: '⭐', title: 'Star Topology Setup', text: 'Help me demonstrate a Star Topology in Cisco Packet Tracer with step-by-step guidance.' },
  { cat: 'Routing', icon: '🗺️', title: 'Default Gateway Reachability', text: "PC1 can't reach Server 192.168.30.10 — gateway ping works, help me troubleshoot." },
  { cat: 'Routing', icon: '🔀', title: 'Static Route Config', text: 'How do I add a static route on a Cisco router and verify it in the routing table?' },
  { cat: 'Switching', icon: '📡', title: 'Inter-VLAN Communication', text: "PCs in VLAN 10 cannot communicate with VLAN 20. How do I configure inter-VLAN routing?" },
  { cat: 'Switching', icon: '🔌', title: 'Interface Down Diagnostic', text: 'My router interface is showing administratively down. What are the exact fix commands?' },
  { cat: 'IP / DHCP', icon: '🌐', title: 'DHCP Pool Configuration', text: 'PC is not getting an IP address from the router DHCP pool. How do I configure and fix it?' },
  { cat: 'IP / DHCP', icon: '⚠️', title: 'Duplicate IP Conflict', text: 'Two PCs keep losing connection due to duplicate IP assignment. How to diagnose and resolve?' },
  { cat: 'General', icon: '⚡', title: 'Direct PC-to-PC Link', text: 'How do I connect two PCs directly with a crossover cable and test connectivity?' },
];

const CATEGORIES = ['All', 'Topology', 'Routing', 'Switching', 'IP / DHCP', 'General'];

const STATUS_STEPS = [
  { key: 'COLLECTING_EVIDENCE', label: 'Collect Evidence' },
  { key: 'ANALYZING', label: 'Analyzing' },
  { key: 'READY_FOR_HUMAN_REVIEW', label: 'Human Review' },
  { key: 'FIX_IN_PROGRESS', label: 'Apply Fix' },
  { key: 'VERIFYING', label: 'Verify' },
  { key: 'RESOLVED', label: '✓ Resolved' },
];
const STATUS_ORDER = STATUS_STEPS.map(s => s.key);

const SKILL_LEVELS = [
  { id: 'beginner', label: '🌱 Beginner', desc: 'Visual GUI clicks & step-by-step explanations' },
  { id: 'intermediate', label: '⚡ Intermediate', desc: 'Standard CCNA terminology & CLI syntax' },
  { id: 'expert', label: '🔬 Expert', desc: 'RFC specs, protocol timers & concise IOS commands' },
];

/* ─── Copy Button with tactile feedback ────────────────────────────────────── */
function CopyButton({ text }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      onClick={() => {
        navigator.clipboard.writeText(text);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      }}
      className={`copy-code-btn ${copied ? 'copied' : ''}`}
      title="Copy to clipboard"
    >
      {copied ? '✓ Copied' : '📋 Copy'}
    </button>
  );
}

/* ─── Message Component with Border Beam & Code Syntax ─────────────────────── */
function ChatMessage({ msg }) {
  const isUser = msg.role === 'user';

  const renderContent = (text) => {
    if (!text) return null;
    const parts = text.split(/(```[\s\S]*?```)/g);
    return parts.map((part, i) => {
      if (part.startsWith('```')) {
        const lines = part.split('\n');
        const lang = lines[0].replace('```', '').trim() || 'ios';
        const code = lines.slice(1, -1).join('\n');
        return (
          <div key={i} className="code-block-container beam-card">
            <div className="code-block-header">
              <span className="code-lang-tag">⚙️ {lang.toUpperCase()}</span>
              <CopyButton text={code} />
            </div>
            <pre className="code-pre">
              <code>{code}</code>
            </pre>
          </div>
        );
      }
      return <FormattedMessage key={i} content={part} />;
    });
  };

  return (
    <div className={`chat-message-row ${isUser ? 'user-row' : 'assistant-row'}`}>
      <div className="message-sender-tag">
        {isUser ? (
          <span className="sender-pill user-pill">
            <span className="sender-icon">👤</span> You
          </span>
        ) : (
          <span className="sender-pill assistant-pill">
            <span className="sender-icon">🤖</span> NetSage AI
            <span className="assistant-dot"></span>
          </span>
        )}
      </div>

      <div className={`message-bubble ${isUser ? 'user-bubble' : 'assistant-bubble'}`}>
        {isUser ? (
          <div className="user-text-content">{msg.text}</div>
        ) : (
          <div className="assistant-text-content">{renderContent(msg.text)}</div>
        )}
      </div>
    </div>
  );
}

/* ─── Main Assistant Component ─────────────────────────────────────────────── */
export default function Assistant() {
  const [caseId, setCaseId] = useState(null);
  const [caseStatus, setCaseStatus] = useState('NEW');
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  // Model Selection (Task 02)
  const [selectedModel, setSelectedModel] = useState(() => {
    try {
      return localStorage.getItem('netsage_model') || 'gemini-3.5-flash';
    } catch {
      return 'gemini-3.5-flash';
    }
  });
  const [showModelDropdown, setShowModelDropdown] = useState(false);

  // Skill Level Selection
  const [skillLevel, setSkillLevel] = useState('intermediate');
  const [showSkillDropdown, setShowSkillDropdown] = useState(false);

  // Topology Context Panel
  const [showTopology, setShowTopology] = useState(false);
  const [topologyText, setTopologyText] = useState('');
  const [topologyDevices, setTopologyDevices] = useState([]);

  // CLI Evidence Drawer
  const [showCliDrawer, setShowCliDrawer] = useState(false);
  const [cliPaste, setCliPaste] = useState('');
  const [cliCommand, setCliCommand] = useState('show ip route');
  const [cliDevice, setCliDevice] = useState('R1');

  // Suggested Follow-ups
  const [suggestedFollowups, setSuggestedFollowups] = useState([]);

  // Category filter
  const [activeCategory, setActiveCategory] = useState('All');

  // Review & Verification states
  const [reviewReason, setReviewReason] = useState('');
  const [isEditingDiagnosis, setIsEditingDiagnosis] = useState(false);
  const [editedDiagnosisText, setEditedDiagnosisText] = useState('');
  const [verificationInput, setVerificationInput] = useState('');

  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const modelDropdownRef = useRef(null);
  const skillDropdownRef = useRef(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);
  useEffect(scrollToBottom, [messages, loading]);

  // Persist selected model
  const handleModelChange = (modelId) => {
    setSelectedModel(modelId);
    setShowModelDropdown(false);
    try {
      localStorage.setItem('netsage_model', modelId);
    } catch {}
  };

  // Close dropdowns on outside click
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (modelDropdownRef.current && !modelDropdownRef.current.contains(e.target)) {
        setShowModelDropdown(false);
      }
      if (skillDropdownRef.current && !skillDropdownRef.current.contains(e.target)) {
        setShowSkillDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // Parse topology devices
  useEffect(() => {
    const matches = topologyText.match(/\b(PC\d*|Router\d*|R\d+|SW\d*|Switch\d*|Server\d*|S\d+)\b/gi) || [];
    setTopologyDevices([...new Set(matches.map(m => m.toUpperCase()))]);
  }, [topologyText]);

  const resetSession = () => {
    setCaseId(null);
    setCaseStatus('NEW');
    setMessages([]);
    setInput('');
    setCliPaste('');
    setSuggestedFollowups([]);
    setShowCliDrawer(false);
    setVerificationInput('');
    setReviewReason('');
  };

  const sendMessage = async (customText = null, cliEvidence = null, device = null, cmd = null) => {
    const text = customText !== null ? customText : input.trim();
    if (!text && !cliEvidence) return;
    setInput('');
    setSuggestedFollowups([]);
    setLoading(true);

    const displayText = cliEvidence
      ? `**[${device || 'Device'} — ${cmd || 'CLI Output'}]**\n\`\`\`\n${cliEvidence}\n\`\`\``
      : text;
    setMessages(prev => [...prev, { role: 'user', text: displayText }]);

    let activeCid = caseId;

    try {
      if (!activeCid) {
        const startRes = await chatApi.start(text, topologyText || undefined, undefined, selectedModel, skillLevel);
        activeCid = startRes.case_id;
        setCaseId(activeCid);
        setCaseStatus(startRes.status || 'COLLECTING_EVIDENCE');
      }

      const res = await chatApi.sendMessage(
        activeCid,
        text || 'Evidence submitted.',
        cliEvidence,
        device,
        cmd,
        selectedModel,
        skillLevel,
        topologyText || undefined
      );

      if (res.messages?.length > 0) setMessages(res.messages);
      if (res.status) setCaseStatus(res.status);
      if (res.suggested_followups?.length > 0) setSuggestedFollowups(res.suggested_followups);
      setShowCliDrawer(false);
      setCliPaste('');
    } catch (e) {
      setMessages(prev => [...prev, { role: 'assistant', text: `⚠️ ${e.message}` }]);
    } finally {
      setLoading(false);
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  };

  const submitReview = async (decision) => {
    if (!caseId) return;
    setLoading(true);
    try {
      const res = await chatApi.review(
        caseId,
        decision,
        decision === 'EDITED' ? editedDiagnosisText : undefined,
        reviewReason || undefined,
        'Network Administrator'
      );
      setCaseStatus(res.status);
      const updated = await chatApi.getCase(caseId);
      if (updated?.messages) setMessages(updated.messages);
      setIsEditingDiagnosis(false);
      setReviewReason('');
    } catch (e) {
      alert(`Review error: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const submitVerification = async () => {
    if (!caseId || !verificationInput.trim()) return;
    setLoading(true);
    try {
      const res = await chatApi.verify(caseId, verificationInput.trim(), 'ping');
      setCaseStatus(res.status);
      const updated = await chatApi.getCase(caseId);
      if (updated?.messages) setMessages(updated.messages);
    } catch (e) {
      alert(`Verification error: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const filteredQuickStarts = activeCategory === 'All'
    ? QUICK_STARTS
    : QUICK_STARTS.filter(q => q.cat === activeCategory);

  const currentStepIdx = STATUS_ORDER.indexOf(caseStatus);
  const isActiveFaultCase = STATUS_ORDER.includes(caseStatus) && caseStatus !== 'NEW';
  const activeModelObj = GEMINI_MODELS.find(m => m.id === selectedModel) || GEMINI_MODELS[0];
  const activeSkillObj = SKILL_LEVELS.find(s => s.id === skillLevel) || SKILL_LEVELS[1];

  return (
    <div className="troubleshooter-container">
      {/* ── Top Control Bar (Beam + Metal) ── */}
      <div className="troubleshooter-toolbar metal-panel">
        <div className="toolbar-left">
          {/* Active Gemini Model Selector Dropdown (Task 02) */}
          <div className="model-selector-dropdown-wrapper" ref={modelDropdownRef}>
            <button
              onClick={() => setShowModelDropdown(!showModelDropdown)}
              className="model-picker-btn metal-btn"
              title="Select Gemini AI Model"
            >
              <span className="model-icon">⚡</span>
              <div className="model-info-block">
                <span className="model-label">{activeModelObj.label}</span>
                <span className="model-speed">{activeModelObj.speed}</span>
              </div>
              <span className="dropdown-arrow">{showModelDropdown ? '▲' : '▼'}</span>
            </button>

            {showModelDropdown && (
              <div className="model-dropdown-menu beam-dropdown">
                <div className="dropdown-header">Select Gemini Model</div>
                {GEMINI_MODELS.map(m => (
                  <button
                    key={m.id}
                    onClick={() => handleModelChange(m.id)}
                    className={`model-option-row ${m.id === selectedModel ? 'selected' : ''}`}
                  >
                    <div className="option-title-line">
                      <span className="option-name">{m.label}</span>
                      <span className="option-badge">{m.badge}</span>
                    </div>
                    <div className="option-desc">{m.desc}</div>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Skill Level Selector Dropdown */}
          <div className="skill-selector-wrapper" ref={skillDropdownRef}>
            <button
              onClick={() => setShowSkillDropdown(!showSkillDropdown)}
              className="skill-picker-btn metal-btn"
              title="Change Explanation Level"
            >
              <span>{activeSkillObj.label}</span>
              <span className="dropdown-arrow">{showSkillDropdown ? '▲' : '▼'}</span>
            </button>

            {showSkillDropdown && (
              <div className="skill-dropdown-menu beam-dropdown">
                <div className="dropdown-header">Explanation Level</div>
                {SKILL_LEVELS.map(s => (
                  <button
                    key={s.id}
                    onClick={() => { setSkillLevel(s.id); setShowSkillDropdown(false); }}
                    className={`skill-option-row ${s.id === skillLevel ? 'selected' : ''}`}
                  >
                    <div className="skill-name">{s.label}</div>
                    <div className="skill-desc">{s.desc}</div>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Active Case ID Badge */}
          {caseId && (
            <div className="case-id-badge metal-badge">
              <span className="case-dot"></span>
              <span>Case: <strong>{caseId}</strong></span>
            </div>
          )}
        </div>

        <div className="toolbar-right">
          {/* Set Topology Drawer Toggle */}
          <button
            onClick={() => setShowTopology(!showTopology)}
            className={`toolbar-action-btn metal-btn ${showTopology ? 'active' : ''}`}
            title="Configure Topology Context"
          >
            <span>🗺️</span>
            <span>{showTopology ? 'Hide Topology' : 'Lab Topology'}</span>
            {topologyDevices.length > 0 && (
              <span className="count-pill">{topologyDevices.length}</span>
            )}
          </button>

          {/* Clear Session / New Case */}
          <button
            onClick={resetSession}
            className="toolbar-action-btn metal-btn new-case-btn"
            title="Start a fresh troubleshooting session"
          >
            <span>+</span>
            <span>New Chat</span>
          </button>
        </div>
      </div>

      {/* ── Main Content Split (Topology Drawer + Chat Viewport) ── */}
      <div className="troubleshooter-workspace">
        {/* ── Slide-Over Topology Context Panel ── */}
        {showTopology && (
          <aside className="topology-sidebar beam-card">
            <div className="sidebar-title-bar">
              <div className="title-with-icon">
                <span className="sidebar-icon">🗺️</span>
                <span className="sidebar-heading">Lab Topology Context</span>
              </div>
              <button onClick={() => setShowTopology(false)} className="close-btn">✕</button>
            </div>

            <p className="topology-hint">
              Paste or type your Packet Tracer devices and IP schema. NetSage AI incorporates this topology into every reasoning step.
            </p>

            <textarea
              className="topology-textarea text-input"
              rows={8}
              placeholder={"Example:\nPC1 (192.168.1.1) → SW1 (Fa0/1)\nSW1 (Fa0/24) → R1 (G0/0 - 192.168.1.254)\nR1 (S0/0/0 - 10.0.0.1) → R2 (S0/0/0 - 10.0.0.2)\nR2 (G0/0) → Server (192.168.30.10)"}
              value={topologyText}
              onChange={e => setTopologyText(e.target.value)}
            />

            {topologyDevices.length > 0 && (
              <div className="detected-devices-box">
                <div className="devices-label">Detected Topology Devices:</div>
                <div className="devices-chips-wrap">
                  {topologyDevices.map(d => (
                    <span key={d} className="device-chip metal-badge">{d}</span>
                  ))}
                </div>
              </div>
            )}
          </aside>
        )}

        {/* ── Chat Feed Area ── */}
        <div className="chat-feed-container">
          {/* Status Progress Stepper (when troubleshooting) */}
          {isActiveFaultCase && (
            <div className="status-stepper-bar metal-panel">
              {STATUS_STEPS.map((s, idx, arr) => {
                const stepIdx = STATUS_ORDER.indexOf(s.key);
                const isActive = caseStatus === s.key;
                const isDone = stepIdx < currentStepIdx;
                return (
                  <div key={s.key} className="step-node-wrap">
                    <div className={`step-node ${isActive ? 'active' : ''} ${isDone ? 'done' : ''}`}>
                      <span className="step-icon">{isDone ? '✓' : idx + 1}</span>
                      <span className="step-text">{s.label}</span>
                    </div>
                    {idx < arr.length - 1 && <span className="step-connector">›</span>}
                  </div>
                );
              })}
            </div>
          )}

          {/* Messages Scroll Area */}
          <div className="messages-scroll-area">
            {/* Welcome Screen (Codefronts Bento Style) */}
            {messages.length === 0 && (
              <div className="welcome-bento-hero">
                <div className="hero-badge-wrap">
                  <div className="beam-glow-hero"></div>
                  <div className="hero-chip metal-badge">
                    <span className="sparkle">✨</span> Cisco Packet Tracer Intelligence
                  </div>
                </div>

                <h1 className="hero-headline">
                  What would you like to solve or build today?
                </h1>
                <p className="hero-subtext">
                  Ask any CCNA networking question, request lab demonstrations, or troubleshoot connectivity issues step-by-step with real-time Cisco IOS guidance.
                </p>

                {/* Category Pill Filters */}
                <div className="category-pills-row">
                  {CATEGORIES.map(cat => (
                    <button
                      key={cat}
                      onClick={() => setActiveCategory(cat)}
                      className={`category-pill ${activeCategory === cat ? 'active' : ''}`}
                    >
                      {cat}
                    </button>
                  ))}
                </div>

                {/* Bento Quick-Start Grid (Codefronts Style) */}
                <div className="quick-start-bento-grid">
                  {filteredQuickStarts.map(qs => (
                    <div
                      key={qs.title}
                      onClick={() => sendMessage(qs.text)}
                      className="bento-card beam-card"
                    >
                      <div className="bento-icon-box">{qs.icon}</div>
                      <div className="bento-content">
                        <div className="bento-title">{qs.title}</div>
                        <div className="bento-desc">{qs.text}</div>
                      </div>
                      <span className="bento-arrow">→</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Conversation Messages */}
            {messages.map((m, idx) => (
              <ChatMessage key={idx} msg={m} />
            ))}

            {/* Thinking / Streaming Indicator */}
            {loading && (
              <div className="thinking-row">
                <div className="thinking-bubble beam-card">
                  <div className="thinking-dots">
                    <div className="dot"></div>
                    <div className="dot"></div>
                    <div className="dot"></div>
                  </div>
                  <span className="thinking-label">
                    NetSage AI ({activeModelObj.label}) is analyzing…
                  </span>
                </div>
              </div>
            )}

            {/* Interactive Suggested Follow-ups */}
            {suggestedFollowups.length > 0 && !loading && (
              <div className="suggested-followups-row">
                <span className="followup-label">Suggested next steps:</span>
                <div className="followup-chips-wrap">
                  {suggestedFollowups.map((s, i) => (
                    <button
                      key={i}
                      onClick={() => sendMessage(s)}
                      className="followup-chip metal-btn"
                    >
                      <span>💬</span> {s}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Human Review Gate Card */}
            {caseStatus === 'READY_FOR_HUMAN_REVIEW' && (
              <div className="human-review-card beam-card">
                <div className="review-header">
                  <div className="review-title">
                    <span className="shield-icon">🛡️</span>
                    <span>Human Review & Approval Gate</span>
                  </div>
                  <span className="required-badge">Action Required</span>
                </div>
                <p className="review-intro">
                  The AI and deterministic rule engine have formulated a root cause hypothesis and remediation script. Please review and authorize:
                </p>

                {isEditingDiagnosis && (
                  <textarea
                    className="text-input edit-diagnosis-input"
                    rows={3}
                    value={editedDiagnosisText}
                    onChange={e => setEditedDiagnosisText(e.target.value)}
                    placeholder="Enter edited diagnosis text..."
                  />
                )}

                <input
                  className="text-input review-notes-input"
                  placeholder="Reviewer notes / rationale (optional)…"
                  value={reviewReason}
                  onChange={e => setReviewReason(e.target.value)}
                />

                <div className="review-actions-row">
                  <button
                    className="review-btn accept-btn metal-btn"
                    onClick={() => submitReview('ACCEPTED')}
                    disabled={loading}
                  >
                    ✓ ACCEPT DIAGNOSIS
                  </button>
                  <button
                    className="review-btn edit-btn metal-btn"
                    onClick={() => {
                      if (!isEditingDiagnosis) setIsEditingDiagnosis(true);
                      else submitReview('EDITED');
                    }}
                    disabled={loading}
                  >
                    {isEditingDiagnosis ? '💾 Submit Edited' : '✏️ EDIT'}
                  </button>
                  <button
                    className="review-btn reject-btn metal-btn"
                    onClick={() => submitReview('REJECTED')}
                    disabled={loading}
                  >
                    ✕ REJECT
                  </button>
                </div>
              </div>
            )}

            {/* Post-Fix Verification Card */}
            {caseStatus === 'FIX_IN_PROGRESS' && (
              <div className="verification-card beam-card">
                <div className="verification-header">
                  <span className="flask-icon">🧪</span>
                  <span>Post-Fix Verification Required</span>
                </div>
                <p className="verification-text">
                  After running the fix commands on your Packet Tracer device, paste the verification output (e.g. <code>ping &lt;destination&gt;</code> or <code>show ip route</code>) below:
                </p>
                <textarea
                  className="text-input verification-textarea"
                  rows={3}
                  placeholder="Paste verification command output here…"
                  value={verificationInput}
                  onChange={e => setVerificationInput(e.target.value)}
                />
                <button
                  className="submit-verification-btn metal-btn"
                  onClick={submitVerification}
                  disabled={loading || !verificationInput.trim()}
                >
                  ✓ Submit Verification Evidence
                </button>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* ── Slide-up CLI Evidence Drawer ── */}
          {showCliDrawer && (
            <div className="cli-drawer-panel beam-card">
              <div className="drawer-top-row">
                <div className="drawer-title">
                  <span>📋</span> Paste Cisco CLI Show Command Output
                </div>
                <button onClick={() => setShowCliDrawer(false)} className="close-btn">✕</button>
              </div>

              <div className="drawer-controls-row">
                <div className="control-group">
                  <label>Device Name:</label>
                  <input
                    className="text-input"
                    placeholder="e.g. R1, SW1, PC1"
                    value={cliDevice}
                    onChange={e => setCliDevice(e.target.value)}
                  />
                </div>

                <div className="control-group flex-1">
                  <label>Executed Command:</label>
                  <select
                    className="text-input"
                    value={cliCommand}
                    onChange={e => setCliCommand(e.target.value)}
                  >
                    <option value="show ip route">show ip route</option>
                    <option value="show ip interface brief">show ip interface brief</option>
                    <option value="show vlan brief">show vlan brief</option>
                    <option value="show interfaces trunk">show interfaces trunk</option>
                    <option value="show access-lists">show access-lists</option>
                    <option value="show running-config">show running-config</option>
                    <option value="show ip dhcp binding">show ip dhcp binding</option>
                    <option value="ipconfig">ipconfig</option>
                    <option value="ping">ping output</option>
                  </select>
                </div>
              </div>

              <textarea
                className="text-input cli-paste-textarea"
                rows={5}
                placeholder="Paste raw Cisco IOS terminal output here…"
                value={cliPaste}
                onChange={e => setCliPaste(e.target.value)}
              />

              <div className="drawer-footer-actions">
                <button
                  className="metal-btn cancel-btn"
                  onClick={() => setShowCliDrawer(false)}
                >
                  Cancel
                </button>
                <button
                  className="metal-btn submit-evidence-btn"
                  onClick={() => {
                    if (cliPaste.trim()) sendMessage('', cliPaste.trim(), cliDevice, cliCommand);
                  }}
                  disabled={loading || !cliPaste.trim()}
                >
                  Submit CLI Evidence →
                </button>
              </div>
            </div>
          )}

          {/* ── Radiant Beam Prompt Bar (beam.jakubantalik.com Style) ── */}
          <div className="prompt-bar-container">
            <div className="beam-input-wrapper">
              <div className="border-beam-aura"></div>

              <button
                onClick={() => setShowCliDrawer(!showCliDrawer)}
                className={`cli-toggle-btn metal-btn ${showCliDrawer ? 'active' : ''}`}
                title="Paste CLI output"
                disabled={loading}
              >
                <span>📋</span>
                <span className="btn-text">Paste CLI</span>
              </button>

              <input
                ref={inputRef}
                className="main-chat-input"
                placeholder="Ask how to build a topology or describe a Packet Tracer fault…"
                value={input}
                onChange={e => setInput(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && !e.shiftKey && sendMessage()}
                disabled={loading}
              />

              <button
                onClick={() => sendMessage()}
                disabled={loading || !input.trim()}
                className="beam-send-btn"
                title="Send Message"
              >
                <span className="send-icon">➔</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
