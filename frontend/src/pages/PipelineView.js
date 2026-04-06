import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { FiDownload, FiBarChart2, FiZap, FiTrash2, FiArrowLeft, FiDollarSign, FiAlertTriangle, FiShield, FiCheckCircle, FiInfo } from 'react-icons/fi';
import DAGVisualization from '../components/DAGVisualization';
import { getPipeline, getPipelineDAG, analyzePipeline, optimizePipeline, exportPipeline, deletePipeline, getCostAnalysis, debugPipelineError } from '../services/api';
import './PipelineView.css';

function PipelineView() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [pipeline, setPipeline] = useState(null);
  const [dagData, setDagData] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [optimization, setOptimization] = useState(null);
  const [costData, setCostData] = useState(null);
  const [debugResult, setDebugResult] = useState(null);
  const [activeTab, setActiveTab] = useState('dag');
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [optimizing, setOptimizing] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [loadingCosts, setLoadingCosts] = useState(false);
  const [debugging, setDebugging] = useState(false);
  const [debugError, setDebugError] = useState('');
  const [errorMessage, setErrorMessage] = useState('');
  const [activityName, setActivityName] = useState('');
  const [toast, setToast] = useState(null);

  const showToast = (message, type = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3000);
  };

  useEffect(() => {
    Promise.all([
      getPipeline(id).then(r => setPipeline(r.data)),
      getPipelineDAG(id).then(r => setDagData(r.data)),
    ])
      .catch(() => showToast('Failed to load pipeline', 'error'))
      .finally(() => setLoading(false));
  }, [id]);

  const handleAnalyze = async () => {
    setAnalyzing(true);
    try {
      const res = await analyzePipeline(id);
      setAnalysis(res.data);
      setActiveTab('analysis');
      showToast('Analysis complete');
    } catch {
      showToast('Analysis failed', 'error');
    }
    setAnalyzing(false);
  };

  const handleOptimize = async () => {
    setOptimizing(true);
    try {
      const res = await optimizePipeline(id);
      setOptimization(res.data);
      setActiveTab('optimization');
      showToast('Optimization complete');
    } catch {
      showToast('Optimization failed', 'error');
    }
    setOptimizing(false);
  };

  const handleCostAnalysis = async () => {
    setLoadingCosts(true);
    try {
      const res = await getCostAnalysis(id);
      setCostData(res.data);
      setActiveTab('costs');
      showToast('Cost analysis complete');
    } catch {
      showToast('Cost analysis failed', 'error');
    }
    setLoadingCosts(false);
  };

  const handleDebug = async (e) => {
    e.preventDefault();
    if (!errorMessage.trim()) {
      setDebugError('Please enter an error message to debug');
      return;
    }
    setDebugging(true);
    setDebugError('');
    try {
      const res = await debugPipelineError(id, {
        error_message: errorMessage,
        activity_name: activityName || null,
        pipeline_id: id,
      });
      setDebugResult(res.data);
      showToast('Debug analysis complete');
    } catch {
      setDebugError('Debug analysis failed. Please try again.');
    }
    setDebugging(false);
  };

  const handleExport = async () => {
    setExporting(true);
    try {
      const res = await exportPipeline(id);
      const blob = new Blob([JSON.stringify(res.data.optimized_json, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${pipeline?.name || 'pipeline'}_optimized.json`;
      a.click();
      URL.revokeObjectURL(url);
      showToast('Pipeline exported');
    } catch {
      showToast('Export failed', 'error');
    }
    setExporting(false);
  };

  const handleDelete = async () => {
    if (window.confirm('Delete this pipeline?')) {
      await deletePipeline(id);
      navigate('/');
    }
  };

  if (loading) return (
    <div className="pipeline-view">
      <div className="loading-skeleton">
        <div className="skeleton-header" />
        <div className="skeleton-tabs" />
        <div className="skeleton-content" />
      </div>
    </div>
  );

  if (!pipeline) return (
    <div className="pipeline-view">
      <div className="empty-state">
        <FiAlertTriangle style={{ fontSize: '2rem', color: 'var(--danger)' }} />
        <h3>Pipeline not found</h3>
        <button className="btn btn-primary" onClick={() => navigate('/')}>Go to Dashboard</button>
      </div>
    </div>
  );

  const scoreClass = analysis ? (analysis.score >= 80 ? 'score-good' : analysis.score >= 50 ? 'score-fair' : 'score-poor') : '';

  const tabs = [
    { key: 'dag', label: 'DAG View' },
    { key: 'analysis', label: 'Analysis' },
    { key: 'optimization', label: 'Optimization' },
    { key: 'costs', label: 'Cost Analysis' },
    { key: 'debug', label: 'Auto-Debug' },
    { key: 'raw', label: 'Raw JSON' },
  ];

  return (
    <div className="pipeline-view">
      {toast && (
        <div className={`toast toast-${toast.type}`}>
          {toast.type === 'success' ? <FiCheckCircle /> : <FiAlertTriangle />}
          {toast.message}
        </div>
      )}

      <div className="pipeline-header">
        <div className="header-left">
          <button className="btn btn-secondary" onClick={() => navigate('/')}>
            <FiArrowLeft /> Back
          </button>
          <div>
            <h1>{pipeline.name}</h1>
            <div className="pipeline-meta">
              <span className="badge badge-info">{pipeline.pipeline_type}</span>
              <span className="meta-date">{new Date(pipeline.created_at).toLocaleString()}</span>
            </div>
          </div>
        </div>
        <div className="header-actions">
          <button className="btn btn-primary" onClick={handleAnalyze} disabled={analyzing}>
            <FiBarChart2 /> {analyzing ? 'Analyzing...' : 'Analyze'}
          </button>
          <button className="btn btn-success" onClick={handleOptimize} disabled={optimizing}>
            <FiZap /> {optimizing ? 'Optimizing...' : 'Optimize'}
          </button>
          <button className="btn btn-secondary" onClick={handleCostAnalysis} disabled={loadingCosts}>
            <FiDollarSign /> {loadingCosts ? 'Loading...' : 'Costs'}
          </button>
          <button className="btn btn-secondary" onClick={handleExport} disabled={exporting}>
            <FiDownload /> Export
          </button>
          <button className="btn btn-danger" onClick={handleDelete}>
            <FiTrash2 />
          </button>
        </div>
      </div>

      <div className="tabs">
        {tabs.map(tab => (
          <button
            key={tab.key}
            className={`tab ${activeTab === tab.key ? 'active' : ''}`}
            onClick={() => setActiveTab(tab.key)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {activeTab === 'dag' && (
        <div className="card">
          <h3 style={{ marginBottom: 16 }}>Pipeline DAG</h3>
          <DAGVisualization data={dagData} />
        </div>
      )}

      {activeTab === 'analysis' && (
        <div className="analysis-section">
          {analysis ? (
            <>
              <div className="grid-2" style={{ marginBottom: 20 }}>
                <div className="card analysis-summary">
                  <div className="summary-row">
                    <div className={`score-circle ${scoreClass}`}>{analysis.score}</div>
                    <div className="summary-text">
                      <h3>Pipeline Health</h3>
                      <p>{analysis.summary}</p>
                    </div>
                  </div>
                </div>
                <div className="card">
                  <h3 style={{ marginBottom: 12 }}>Issue Breakdown</h3>
                  <div className="issue-stats">
                    <div className="issue-stat">
                      <span className="issue-count critical">{analysis.issues.filter(i => i.severity === 'critical').length}</span>
                      <span>Critical</span>
                    </div>
                    <div className="issue-stat">
                      <span className="issue-count warning">{analysis.issues.filter(i => i.severity === 'warning').length}</span>
                      <span>Warnings</span>
                    </div>
                    <div className="issue-stat">
                      <span className="issue-count info">{analysis.issues.filter(i => i.severity === 'info').length}</span>
                      <span>Info</span>
                    </div>
                  </div>
                </div>
              </div>
              <div className="card">
                <h3 style={{ marginBottom: 16 }}>Issues Found</h3>
                <div className="issues-list">
                  {analysis.issues.map((issue, idx) => (
                    <div key={idx} className="issue-item">
                      <div className="issue-header">
                        <span className={`badge badge-${issue.severity}`}>{issue.severity}</span>
                        <span className="issue-category">{issue.category}</span>
                        {issue.location && <span className="issue-location">{issue.location}</span>}
                      </div>
                      <p className="issue-message">{issue.message}</p>
                      {issue.suggestion && <p className="issue-suggestion">{issue.suggestion}</p>}
                    </div>
                  ))}
                </div>
              </div>
            </>
          ) : (
            <div className="card empty-state">
              <FiBarChart2 style={{ fontSize: '2rem', color: 'var(--accent-primary)' }} />
              <h3>No analysis yet</h3>
              <p>Click "Analyze" to detect inefficiencies</p>
            </div>
          )}
        </div>
      )}

      {activeTab === 'optimization' && (
        <div className="optimization-section">
          {optimization ? (
            <>
              <div className="card" style={{ marginBottom: 20 }}>
                <h3 style={{ marginBottom: 8 }}>Optimization Summary</h3>
                <p className="opt-estimate">{optimization.estimated_improvement}</p>
                {optimization.cost_analysis && (
                  <p className="opt-cost">{optimization.cost_analysis}</p>
                )}
              </div>
              <div className="card">
                <h3 style={{ marginBottom: 16 }}>Optimization Suggestions</h3>
                <div className="optimizations-list">
                  {optimization.optimizations.map((opt, idx) => (
                    <div key={idx} className="opt-item">
                      <div className="opt-header">
                        <span className={`badge badge-${opt.impact}`}>{opt.impact} impact</span>
                        <span className="opt-category">{opt.category}</span>
                      </div>
                      <p className="opt-description">{opt.description}</p>
                      <div className="opt-change">
                        <strong>Suggested Change:</strong>
                        <p>{opt.suggested_change}</p>
                      </div>
                      <p className="opt-explanation">{opt.explanation}</p>
                    </div>
                  ))}
                </div>
              </div>
            </>
          ) : (
            <div className="card empty-state">
              <FiZap style={{ fontSize: '2rem', color: 'var(--accent-primary)' }} />
              <h3>No optimizations yet</h3>
              <p>Click "Optimize" to get suggestions</p>
            </div>
          )}
        </div>
      )}

      {activeTab === 'costs' && (
        <div className="costs-section">
          {costData ? (
            <>
              <div className="grid-2" style={{ marginBottom: 20 }}>
                <div className="card cost-card">
                  <h4>Current Estimated Monthly Cost</h4>
                  <div className="cost-amount">${costData.current_estimate.total_monthly.toFixed(2)}</div>
                  <div className="cost-breakdown">
                    {Object.entries(costData.current_estimate.breakdown).map(([k, v]) => (
                      <div key={k} className="cost-line">
                        <span>{k.replace(/_/g, ' ')}</span>
                        <span>${v.toFixed(2)}</span>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="card cost-card optimized">
                  <h4>Optimized Estimated Cost</h4>
                  <div className="cost-amount savings">${costData.optimized_estimate.total_monthly.toFixed(2)}</div>
                  {costData.potential_savings_percent > 0 && (
                    <div className="savings-badge">
                      Save {costData.potential_savings_percent}%
                    </div>
                  )}
                  <div className="cost-breakdown">
                    {Object.entries(costData.optimized_estimate.breakdown).map(([k, v]) => (
                      <div key={k} className="cost-line">
                        <span>{k.replace(/_/g, ' ')}</span>
                        <span>${v.toFixed(2)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {costData.recommendations.length > 0 && (
                <div className="card" style={{ marginBottom: 20 }}>
                  <h3 style={{ marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
                    <FiDollarSign /> Cost Optimization Recommendations
                  </h3>
                  <div className="cost-recommendations">
                    {costData.recommendations.map((rec, idx) => (
                      <div key={idx} className="cost-rec-item">
                        <div className="cost-rec-header">
                          <span className={`badge badge-${rec.impact}`}>{rec.impact}</span>
                          <strong>{rec.title}</strong>
                          <span className="savings-tag">Saves {rec.estimated_savings}</span>
                        </div>
                        <p>{rec.description}</p>
                        {rec.activities_affected.length > 0 && (
                          <div className="affected-activities">
                            Affects: {rec.activities_affected.join(', ')}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {costData.tier_advice.length > 0 && (
                <div className="card">
                  <h3 style={{ marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
                    <FiInfo /> Service Tier Recommendations
                  </h3>
                  {costData.tier_advice.map((advice, idx) => (
                    <div key={idx} className="tier-advice-item">
                      <strong>{advice.service}</strong>
                      <p>{advice.recommendation}</p>
                    </div>
                  ))}
                </div>
              )}
            </>
          ) : (
            <div className="card empty-state">
              <FiDollarSign style={{ fontSize: '2rem', color: 'var(--accent-primary)' }} />
              <h3>No cost analysis yet</h3>
              <p>Click "Costs" to get Azure cost estimates and savings recommendations</p>
            </div>
          )}
        </div>
      )}

      {activeTab === 'debug' && (
        <div className="debug-section">
          <div className="card" style={{ marginBottom: 20 }}>
            <h3 style={{ marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
              <FiShield /> Pipeline Auto-Debugger
            </h3>
            <p className="text-secondary" style={{ marginBottom: 16 }}>
              Paste an error message from your pipeline run to get an automated root cause analysis with fix recommendations.
            </p>
            <form onSubmit={handleDebug}>
              <div className="form-group">
                <label>Error Message</label>
                <textarea
                  value={errorMessage}
                  onChange={e => setErrorMessage(e.target.value)}
                  placeholder="Paste the error message from your pipeline run..."
                  className="form-textarea"
                  rows={4}
                />
              </div>
              <div className="form-group">
                <label>Failing Activity Name (optional)</label>
                <input
                  type="text"
                  value={activityName}
                  onChange={e => setActivityName(e.target.value)}
                  placeholder="e.g., Copy_CustomerData"
                  className="form-input"
                />
              </div>
              {debugError && <div className="error-message"><FiAlertTriangle /> {debugError}</div>}
              <button type="submit" className="btn btn-primary" disabled={debugging}>
                <FiShield /> {debugging ? 'Analyzing...' : 'Debug Error'}
              </button>
            </form>
          </div>

          {debugResult && (
            <div className="debug-results">
              <div className="card" style={{ marginBottom: 16 }}>
                <div className="debug-header">
                  <span className={`badge badge-${debugResult.confidence === 'high' ? 'info' : 'warning'}`}>
                    {debugResult.confidence} confidence
                  </span>
                  <span className="debug-category">{debugResult.category}</span>
                </div>
                <h3 style={{ margin: '12px 0 8px' }}>Root Cause</h3>
                <p>{debugResult.root_cause}</p>
              </div>

              <div className="grid-2" style={{ marginBottom: 16 }}>
                <div className="card">
                  <h4 style={{ marginBottom: 12, color: 'var(--accent-primary)' }}>Fix Steps</h4>
                  <ol className="debug-steps">
                    {debugResult.fix_steps.map((step, idx) => (
                      <li key={idx}>{step}</li>
                    ))}
                  </ol>
                </div>
                <div className="card">
                  <h4 style={{ marginBottom: 12, color: '#00d4aa' }}>Prevention</h4>
                  <ul className="debug-prevention">
                    {debugResult.prevention.map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {debugResult.activity_issues.length > 0 && (
                <div className="card" style={{ marginBottom: 16 }}>
                  <h4 style={{ marginBottom: 12 }}>Activity Configuration Issues</h4>
                  {debugResult.activity_issues.map((issue, idx) => (
                    <div key={idx} className="activity-issue">
                      <strong>{issue.issue}</strong>
                      <p>{issue.recommendation}</p>
                    </div>
                  ))}
                </div>
              )}

              {debugResult.ai_analysis && (
                <div className="card">
                  <h4 style={{ marginBottom: 12 }}>AI Deep Analysis</h4>
                  <div className="ai-analysis-content">
                    {debugResult.ai_analysis}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {activeTab === 'raw' && (
        <div className="card">
          <h3 style={{ marginBottom: 16 }}>Raw Pipeline JSON</h3>
          <pre className="raw-json">{JSON.stringify(pipeline.raw_json, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}

export default PipelineView;
