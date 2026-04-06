import React, { useState, useEffect } from 'react';
import { FiCode, FiCopy, FiCheck } from 'react-icons/fi';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { generateCode, listPipelines } from '../services/api';
import './CodeGen.css';

function CodeGen() {
  const [prompt, setPrompt] = useState('');
  const [language, setLanguage] = useState('sql');
  const [context, setContext] = useState('');
  const [pipelineId, setPipelineId] = useState('');
  const [pipelines, setPipelines] = useState([]);
  const [result, setResult] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    listPipelines().then(r => setPipelines(r.data)).catch(() => {});
  }, []);

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!prompt.trim()) return;

    setGenerating(true);
    setError('');
    try {
      const res = await generateCode({
        prompt,
        language,
        context,
        pipeline_id: pipelineId || null,
      });
      setResult(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Code generation failed.');
    }
    setGenerating(false);
  };

  const handleCopy = () => {
    if (result?.code) {
      navigator.clipboard.writeText(result.code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const examples = [
    { lang: 'sql', text: 'Create a stored procedure for SCD Type 2 dimension loading' },
    { lang: 'sql', text: 'Write a query to find duplicate records across partitions' },
    { lang: 'pyspark', text: 'Read parquet files and perform a window aggregation' },
    { lang: 'pyspark', text: 'Create a Delta Lake merge (upsert) operation' },
  ];

  return (
    <div className="codegen-page">
      <div className="page-header">
        <h1>Code Generator</h1>
        <p>Generate optimized SQL and PySpark code with AI</p>
      </div>

      <div className="codegen-layout">
        <div className="codegen-input-section">
          <form onSubmit={handleGenerate}>
            <div className="form-group">
              <label>Language</label>
              <div className="language-toggle">
                <button
                  type="button"
                  className={`lang-btn ${language === 'sql' ? 'active' : ''}`}
                  onClick={() => setLanguage('sql')}
                >
                  SQL
                </button>
                <button
                  type="button"
                  className={`lang-btn ${language === 'pyspark' ? 'active' : ''}`}
                  onClick={() => setLanguage('pyspark')}
                >
                  PySpark
                </button>
              </div>
            </div>

            <div className="form-group">
              <label>Pipeline Context (optional)</label>
              <select
                value={pipelineId}
                onChange={e => setPipelineId(e.target.value)}
                className="form-input"
              >
                <option value="">No pipeline context</option>
                {pipelines.map(p => (
                  <option key={p.id} value={p.id}>{p.name}</option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label>Describe what you need</label>
              <textarea
                value={prompt}
                onChange={e => setPrompt(e.target.value)}
                placeholder="e.g., Create a stored procedure for incremental loading with watermark pattern..."
                className="form-textarea"
                rows={4}
              />
            </div>

            <div className="form-group">
              <label>Additional Context (optional)</label>
              <textarea
                value={context}
                onChange={e => setContext(e.target.value)}
                placeholder="Table schemas, column names, business rules..."
                className="form-textarea"
                rows={3}
              />
            </div>

            {error && <div className="error-message">{error}</div>}

            <button type="submit" className="btn btn-primary" disabled={generating || !prompt.trim()}>
              <FiCode /> {generating ? 'Generating...' : 'Generate Code'}
            </button>
          </form>

          <div className="examples-section">
            <h4>Try these examples:</h4>
            <div className="example-chips">
              {examples.map((ex, idx) => (
                <button
                  key={idx}
                  className="example-chip"
                  onClick={() => { setPrompt(ex.text); setLanguage(ex.lang); }}
                >
                  <span className="chip-lang">{ex.lang}</span>
                  {ex.text}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="codegen-output-section">
          {result ? (
            <div className="card code-result">
              <div className="code-header">
                <span className="code-lang-badge">{result.language.toUpperCase()}</span>
                <button className="btn btn-secondary btn-sm" onClick={handleCopy}>
                  {copied ? <><FiCheck /> Copied!</> : <><FiCopy /> Copy</>}
                </button>
              </div>
              <SyntaxHighlighter
                language={result.language === 'pyspark' ? 'python' : 'sql'}
                style={oneDark}
                customStyle={{
                  borderRadius: '8px',
                  fontSize: '0.85rem',
                  margin: 0,
                }}
                showLineNumbers
              >
                {result.code}
              </SyntaxHighlighter>
              {result.explanation && (
                <div className="code-explanation">
                  <strong>Explanation:</strong>
                  <p>{result.explanation}</p>
                </div>
              )}
            </div>
          ) : (
            <div className="card empty-state">
              <FiCode style={{ fontSize: '2rem', marginBottom: 12, color: 'var(--accent-primary)' }} />
              <h3>Generated code will appear here</h3>
              <p>Describe what you need and click Generate</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default CodeGen;
