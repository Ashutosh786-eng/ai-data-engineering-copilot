import React, { useState, useEffect } from 'react';
import { FiGitBranch, FiPlus, FiMinus, FiEdit } from 'react-icons/fi';
import { listPipelines, comparePipelines } from '../services/api';
import './Compare.css';

function Compare() {
  const [pipelines, setPipelines] = useState([]);
  const [pipelineA, setPipelineA] = useState('');
  const [pipelineB, setPipelineB] = useState('');
  const [result, setResult] = useState(null);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    listPipelines().then(r => setPipelines(r.data)).catch(() => {});
  }, []);

  const handleCompare = async () => {
    if (!pipelineA || !pipelineB) {
      setError('Please select two pipelines to compare.');
      return;
    }
    if (pipelineA === pipelineB) {
      setError('Please select two different pipelines.');
      return;
    }

    setComparing(true);
    setError('');
    try {
      const res = await comparePipelines({
        pipeline_id_a: pipelineA,
        pipeline_id_b: pipelineB,
      });
      setResult(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Comparison failed.');
    }
    setComparing(false);
  };

  const getIcon = (type) => {
    switch (type) {
      case 'added': return <FiPlus className="diff-icon added" />;
      case 'removed': return <FiMinus className="diff-icon removed" />;
      default: return <FiEdit className="diff-icon modified" />;
    }
  };

  return (
    <div className="compare-page">
      <div className="page-header">
        <h1>Compare Pipelines</h1>
        <p>Compare two pipeline versions and highlight differences</p>
      </div>

      <div className="card compare-selector">
        <div className="compare-inputs">
          <div className="compare-side">
            <label>Pipeline A (Base)</label>
            <select
              value={pipelineA}
              onChange={e => setPipelineA(e.target.value)}
              className="form-input"
            >
              <option value="">Select pipeline...</option>
              {pipelines.map(p => (
                <option key={p.id} value={p.id}>{p.name} ({p.pipeline_type})</option>
              ))}
            </select>
          </div>

          <div className="compare-divider">
            <FiGitBranch />
          </div>

          <div className="compare-side">
            <label>Pipeline B (Compare)</label>
            <select
              value={pipelineB}
              onChange={e => setPipelineB(e.target.value)}
              className="form-input"
            >
              <option value="">Select pipeline...</option>
              {pipelines.map(p => (
                <option key={p.id} value={p.id}>{p.name} ({p.pipeline_type})</option>
              ))}
            </select>
          </div>
        </div>

        {error && <div className="error-message" style={{ marginTop: 16 }}>{error}</div>}

        <button
          className="btn btn-primary"
          onClick={handleCompare}
          disabled={comparing}
          style={{ marginTop: 16 }}
        >
          <FiGitBranch /> {comparing ? 'Comparing...' : 'Compare Pipelines'}
        </button>
      </div>

      {result && (
        <div className="compare-results" style={{ marginTop: 24 }}>
          <div className="card">
            <h3 style={{ marginBottom: 8 }}>Comparison Summary</h3>
            <p className="compare-summary">{result.summary}</p>
            <div className="diff-stats">
              <span className="diff-stat added">
                <FiPlus /> {result.differences.filter(d => d.type === 'added').length} Added
              </span>
              <span className="diff-stat removed">
                <FiMinus /> {result.differences.filter(d => d.type === 'removed').length} Removed
              </span>
              <span className="diff-stat modified">
                <FiEdit /> {result.differences.filter(d => d.type === 'modified').length} Modified
              </span>
            </div>
          </div>

          <div className="card" style={{ marginTop: 16 }}>
            <h3 style={{ marginBottom: 16 }}>Differences</h3>
            {result.differences.length === 0 ? (
              <div className="empty-state">
                <p>No differences found</p>
              </div>
            ) : (
              <div className="diff-list">
                {result.differences.map((diff, idx) => (
                  <div key={idx} className={`diff-item ${diff.type}`}>
                    <div className="diff-header">
                      {getIcon(diff.type)}
                      <span className="diff-path">{diff.path}</span>
                      <span className={`badge badge-${diff.type === 'added' ? 'info' : diff.type === 'removed' ? 'critical' : 'warning'}`}>
                        {diff.type}
                      </span>
                    </div>
                    <div className="diff-values">
                      {diff.old_value !== null && diff.old_value !== undefined && (
                        <div className="diff-value old">
                          <span className="diff-label">Old:</span>
                          <pre>{typeof diff.old_value === 'object' ? JSON.stringify(diff.old_value, null, 2) : String(diff.old_value)}</pre>
                        </div>
                      )}
                      {diff.new_value !== null && diff.new_value !== undefined && (
                        <div className="diff-value new">
                          <span className="diff-label">New:</span>
                          <pre>{typeof diff.new_value === 'object' ? JSON.stringify(diff.new_value, null, 2) : String(diff.new_value)}</pre>
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {!result && (
        <div className="card empty-state" style={{ marginTop: 24 }}>
          <FiGitBranch style={{ fontSize: '2rem', marginBottom: 12, color: 'var(--accent-primary)' }} />
          <h3>Select two pipelines to compare</h3>
          <p>Upload multiple versions of a pipeline to see what changed</p>
        </div>
      )}
    </div>
  );
}

export default Compare;
