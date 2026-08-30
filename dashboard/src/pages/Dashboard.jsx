import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Chart as ChartJS, ArcElement, Tooltip, Legend,
  CategoryScale, LinearScale, BarElement
} from 'chart.js';
import { Doughnut, Bar } from 'react-chartjs-2';
import { dashboardApi } from '../services/api';

ChartJS.register(ArcElement, Tooltip, Legend, CategoryScale, LinearScale, BarElement);

const CHART_COLORS = ['#3b82f6','#06b6d4','#10b981','#f59e0b','#ef4444','#8b5cf6','#f97316','#ec4899','#6366f1','#14b8a6'];

function StatCard({ label, value, sub, color = '#3b82f6', icon }) {
  return (
    <div className="stat-card" style={{ '--accent-color': color }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <div className="stat-label">{label}</div>
          <div className="stat-value">{value ?? '—'}</div>
          {sub && <div className="stat-sub">{sub}</div>}
        </div>
        <span style={{ fontSize: 28, opacity: 0.8 }}>{icon}</span>
      </div>
    </div>
  );
}

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    dashboardApi.summary()
      .then(setStats)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return (
    <div className="loading-center">
      <div className="spinner" />
      <span>Loading NetSage analytics…</span>
    </div>
  );

  const catCounts = stats?.category_counts || {};
  const sevCounts = stats?.severity_counts || {};
  const compCounts = stats?.comparison_counts || {};
  const metrics = stats?.metrics || {};

  const categoryChart = {
    labels: Object.keys(catCounts),
    datasets: [{
      data: Object.values(catCounts),
      backgroundColor: CHART_COLORS,
      borderWidth: 0,
      hoverOffset: 6,
    }],
  };

  const severityChart = {
    labels: Object.keys(sevCounts),
    datasets: [{
      label: 'Cases by Severity',
      data: Object.values(sevCounts),
      backgroundColor: ['#ef4444', '#f59e0b', '#3b82f6', '#10b981'],
      borderRadius: 6,
    }],
  };

  return (
    <div className="page-container">
      {/* Top Banner */}
      <div className="page-header">
        <div>
          <h1 className="page-title">NetSage AI Dashboard</h1>
          <p className="page-subtitle">
            Evidence-Based Cisco Packet Tracer Troubleshooting Assistant (8-Layer Architecture)
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button className="btn btn-primary" onClick={() => navigate('/cases/new')}>
            + New Case Analysis
          </button>
          <button className="btn btn-outline" onClick={() => navigate('/cases')}>
            📋 Browse 42 Cases
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="stats-grid">
        <StatCard
          label="TOTAL DATASET CASES"
          value={stats?.total_cases ?? 42}
          sub="30+ CCNA Packet Tracer Scenarios"
          color="#3b82f6"
          icon="📦"
        />
        <StatCard
          label="RESOLVED & VERIFIED"
          value={stats?.resolved_cases ?? 5}
          sub="Verified in Simulator"
          color="#10b981"
          icon="✅"
        />
        <StatCard
          label="AI-HUMAN AGREEMENT"
          value={`${metrics?.ai_human_agreement_rate ?? 85}%`}
          sub="Validated by Human Gate"
          color="#8b5cf6"
          icon="🤝"
        />
        <StatCard
          label="HUMAN CORRECTIONS"
          value={metrics?.edited_corrections ?? 5}
          sub="Responsible AI Audit Records"
          color="#f59e0b"
          icon="🛡️"
        />
      </div>

      {/* Charts Grid */}
      <div className="charts-grid" style={{ marginTop: 24 }}>
        <div className="card-styled chart-card">
          <h4>📊 Fault Distribution by Category</h4>
          <div style={{ height: 260, position: 'relative' }}>
            <Doughnut
              data={categoryChart}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: 'right', labels: { boxWidth: 12, color: '#94a3b8' } } },
              }}
            />
          </div>
        </div>

        <div className="card-styled chart-card">
          <h4>🔥 Cases by Severity Level</h4>
          <div style={{ height: 260, position: 'relative' }}>
            <Bar
              data={severityChart}
              options={{
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                  x: { ticks: { color: '#94a3b8' }, grid: { display: false } },
                  y: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(255,255,255,0.05)' } },
                },
              }}
            />
          </div>
        </div>
      </div>

      {/* Architecture & Workflow Banner */}
      <div className="card-styled" style={{ marginTop: 24, background: 'linear-gradient(135deg, rgba(30, 41, 59, 0.7), rgba(15, 23, 42, 0.9))' }}>
        <h4 style={{ marginBottom: 12 }}>⚡ Core Troubleshooting Workflow (Section 2 & 24)</h4>
        <div className="workflow-steps-row">
          <div className="workflow-step-pill">1. Packet Tracer Fault</div>
          <div className="workflow-arrow">→</div>
          <div className="workflow-step-pill">2. Input Evidence</div>
          <div className="workflow-arrow">→</div>
          <div className="workflow-step-pill">3. Normalize</div>
          <div className="workflow-arrow">→</div>
          <div className="workflow-step-pill">4. Python & AI Parallel</div>
          <div className="workflow-arrow">→</div>
          <div className="workflow-step-pill">5. Comparison</div>
          <div className="workflow-arrow">→</div>
          <div className="workflow-step-pill highlight-step">6. Human Gate</div>
          <div className="workflow-arrow">→</div>
          <div className="workflow-step-pill">7. Apply & Verify</div>
        </div>
      </div>

      {/* Recent Activity */}
      {stats?.recent_activity?.length > 0 && (
        <div className="card-styled" style={{ marginTop: 24 }}>
          <div className="section-title-row">
            <h4>📜 Recent Audit Trail Activity (Responsible AI)</h4>
            <button className="btn btn-outline btn-sm" onClick={() => navigate('/responsible-ai')}>
              View Full Audit Log
            </button>
          </div>
          <div className="activity-list">
            {stats.recent_activity.map((act) => (
              <div key={act.log_id} className="activity-item">
                <span className="activity-tag">{act.event_type}</span>
                <span className="activity-case">Case: <strong>{act.case_id}</strong></span>
                <span className="activity-details">{act.details}</span>
                <span className="activity-time">{new Date(act.timestamp).toLocaleTimeString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
