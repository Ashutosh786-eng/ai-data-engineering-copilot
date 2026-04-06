import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { FiActivity, FiUpload, FiMessageSquare, FiCode, FiTrendingUp, FiAlertTriangle } from 'react-icons/fi';
import { listPipelines } from '../services/api';
import './Dashboard.css';

function Dashboard() {
  const [pipelines, setPipelines] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    listPipelines()
      .then(res => setPipelines(res.data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const stats = [
    { label: 'Pipelines', value: pipelines.length, icon: FiActivity, color: '#6c63ff' },
    { label: 'Upload', value: 'New', icon: FiUpload, color: '#00d4aa', action: () => navigate('/upload') },
    { label: 'Chat', value: 'Ask AI', icon: FiMessageSquare, color: '#4ecdc4', action: () => navigate('/chat') },
    { label: 'Code Gen', value: 'Generate', icon: FiCode, color: '#ffb347', action: () => navigate('/codegen') },
  ];

  return (
    <div className="dashboard">
      <div className="page-header">
        <h1>Data Engineering Copilot</h1>
        <p>AI-powered pipeline analysis, optimization, and code generation</p>
      </div>

      <div className="grid-4 stats-grid">
        {stats.map(({ label, value, icon: Icon, color, action }) => (
          <div
            key={label}
            className="card stat-card"
            onClick={action}
            style={{ cursor: action ? 'pointer' : 'default' }}
          >
            <div className="stat-icon" style={{ background: `${color}20`, color }}>
              <Icon />
            </div>
            <div className="stat-info">
              <span className="stat-value">{value}</span>
              <span className="stat-label">{label}</span>
            </div>
          </div>
        ))}
      </div>

      <div className="grid-2" style={{ marginTop: 24 }}>
        <div className="card">
          <h3 className="card-title">
            <FiTrendingUp /> Recent Pipelines
          </h3>
          {loading ? (
            <div className="loading-spinner"><div className="spinner" /></div>
          ) : pipelines.length === 0 ? (
            <div className="empty-state">
              <h3>No pipelines yet</h3>
              <p>Upload a pipeline JSON to get started</p>
              <button className="btn btn-primary" onClick={() => navigate('/upload')} style={{ marginTop: 16 }}>
                <FiUpload /> Upload Pipeline
              </button>
            </div>
          ) : (
            <div className="pipeline-list">
              {pipelines.slice(0, 5).map(p => (
                <div
                  key={p.id}
                  className="pipeline-item"
                  onClick={() => navigate(`/pipeline/${p.id}`)}
                >
                  <div className="pipeline-info">
                    <span className="pipeline-name">{p.name}</span>
                    <span className="pipeline-type badge badge-info">{p.pipeline_type}</span>
                  </div>
                  <span className="pipeline-date">
                    {new Date(p.created_at).toLocaleDateString()}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <h3 className="card-title">
            <FiAlertTriangle /> Quick Actions
          </h3>
          <div className="quick-actions">
            <button className="action-btn" onClick={() => navigate('/upload')}>
              <FiUpload />
              <div>
                <strong>Upload Pipeline</strong>
                <span>Parse ADF, Synapse, or Logic App JSON</span>
              </div>
            </button>
            <button className="action-btn" onClick={() => navigate('/chat')}>
              <FiMessageSquare />
              <div>
                <strong>Ask the Copilot</strong>
                <span>Get AI-powered pipeline advice</span>
              </div>
            </button>
            <button className="action-btn" onClick={() => navigate('/codegen')}>
              <FiCode />
              <div>
                <strong>Generate Code</strong>
                <span>Create SQL or PySpark queries</span>
              </div>
            </button>
            <button className="action-btn" onClick={() => navigate('/compare')}>
              <FiActivity />
              <div>
                <strong>Compare Pipelines</strong>
                <span>Diff two pipeline versions</span>
              </div>
            </button>
          </div>
        </div>
      </div>

      <div className="card features-card" style={{ marginTop: 24 }}>
        <h3 className="card-title">Supported Integrations</h3>
        <div className="integrations">
          {['Azure Data Factory', 'Azure Synapse', 'Logic Apps', 'Dataverse', 'Azure SQL', 'PySpark'].map(name => (
            <div key={name} className="integration-badge">{name}</div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default Dashboard;
