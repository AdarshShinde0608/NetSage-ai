import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import Assistant from './pages/Assistant';
import CasesList from './pages/CasesList';
import CaseDetail from './pages/CaseDetail';

export const ThemeContext = React.createContext({
  theme: 'dark',
  toggleTheme: () => {},
});

export default function App() {
  const [theme, setTheme] = useState(() => {
    try {
      return localStorage.getItem('netsage_theme') || 'dark';
    } catch {
      return 'dark';
    }
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    try {
      localStorage.setItem('netsage_theme', theme);
    } catch {}
  }, [theme]);

  const toggleTheme = () => {
    setTheme(prev => (prev === 'dark' ? 'light' : 'dark'));
  };

  return (
    <ThemeContext.Provider value={{ theme, toggleTheme }}>
      <BrowserRouter>
        <div className="app-shell">
          {/* ── Top Bar Header (Codefronts / Beam / Metal style) ── */}
          <header className="app-header">
            <div className="header-left">
              <NavLink to="/" className="brand-badge">
                <div className="brand-icon-beam">
                  <span className="beam-glow"></span>
                  🌐
                </div>
                <div className="brand-text-block">
                  <div className="brand-title">NetSage <span className="brand-accent">AI</span></div>
                  <div className="brand-subtitle">Cisco Packet Tracer Assistant</div>
                </div>
              </NavLink>

              <nav className="header-nav">
                <NavLink
                  to="/"
                  end
                  className={({ isActive }) => `nav-pill ${isActive ? 'active' : ''}`}
                >
                  <span className="nav-icon">🤖</span>
                  <span>AI Troubleshooter</span>
                  <span className="active-beam-indicator"></span>
                </NavLink>

                <NavLink
                  to="/cases"
                  className={({ isActive }) => `nav-pill ${isActive ? 'active' : ''}`}
                >
                  <span className="nav-icon">📁</span>
                  <span>Case History</span>
                </NavLink>
              </nav>
            </div>

            <div className="header-right">
              {/* Live Status Pill */}
              <div className="status-pill metal-pill">
                <span className="status-dot pulsing"></span>
                <span className="status-text">Gemini Engine Live</span>
              </div>

              {/* Theme Toggle Button */}
              <button
                onClick={toggleTheme}
                className="theme-toggle-btn metal-btn"
                title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`}
                aria-label="Toggle Theme"
              >
                <div className="theme-icon-container">
                  {theme === 'dark' ? (
                    <span className="theme-icon sun-icon">☀️</span>
                  ) : (
                    <span className="theme-icon moon-icon">🌙</span>
                  )}
                </div>
                <span className="theme-label">{theme === 'dark' ? 'Light' : 'Dark'}</span>
              </button>
            </div>
          </header>

          {/* ── Main Content Area ── */}
          <main className="app-main-viewport">
            <Routes>
              <Route path="/" element={<Assistant />} />
              <Route path="/assistant" element={<Assistant />} />
              <Route path="/cases" element={<CasesList />} />
              <Route path="/cases/:id" element={<CaseDetail />} />
              <Route path="/cases/:id/review" element={<CaseDetail />} />
              <Route path="*" element={<Assistant />} />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </ThemeContext.Provider>
  );
}

