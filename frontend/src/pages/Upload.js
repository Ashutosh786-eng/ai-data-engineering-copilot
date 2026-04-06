import React, { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDropzone } from 'react-dropzone';
import { FiUploadCloud, FiFile, FiCheck, FiAlertCircle } from 'react-icons/fi';
import { uploadPipeline } from '../services/api';
import api from '../services/api';
import './Upload.css';

function Upload() {
  const [name, setName] = useState('');
  const [pipelineType, setPipelineType] = useState('adf');
  const [jsonContent, setJsonContent] = useState('');
  const [fileName, setFileName] = useState('');
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const onDrop = useCallback((acceptedFiles) => {
    const file = acceptedFiles[0];
    if (!file) return;

    setFileName(file.name);
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const content = e.target.result;
        const parsed = JSON.parse(content);
        setJsonContent(JSON.stringify(parsed, null, 2));
        if (!name) {
          setName(parsed.name || file.name.replace('.json', ''));
        }
        // Auto-detect type
        if (content.includes('Microsoft.Synapse')) setPipelineType('synapse');
        else if (content.includes('Microsoft.Logic')) setPipelineType('logic_app');
        else setPipelineType('adf');
        setError('');
      } catch {
        setError('Invalid JSON file. Please upload a valid pipeline JSON.');
      }
    };
    reader.readAsText(file);
  }, [name]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/json': ['.json'] },
    maxFiles: 1,
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!jsonContent) {
      setError('Please upload or paste a pipeline JSON.');
      return;
    }

    let parsed;
    try {
      parsed = JSON.parse(jsonContent);
    } catch {
      setError('Invalid JSON format.');
      return;
    }

    setUploading(true);
    try {
      const res = await uploadPipeline({
        name: name || 'Unnamed Pipeline',
        pipeline_type: pipelineType,
        raw_json: parsed,
      });
      navigate(`/pipeline/${res.data.id}`);
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed. Please try again.');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="upload-page">
      <div className="page-header">
        <h1>Upload Pipeline</h1>
        <p>Upload your Azure Data Factory, Synapse, or Logic App pipeline JSON</p>
      </div>

      <form onSubmit={handleSubmit} className="upload-form">
        <div className="grid-2">
          <div className="form-group">
            <label>Pipeline Name</label>
            <input
              type="text"
              value={name}
              onChange={e => setName(e.target.value)}
              placeholder="Enter pipeline name"
              className="form-input"
            />
          </div>
          <div className="form-group">
            <label>Pipeline Type</label>
            <select
              value={pipelineType}
              onChange={e => setPipelineType(e.target.value)}
              className="form-input"
            >
              <option value="adf">Azure Data Factory</option>
              <option value="synapse">Azure Synapse Analytics</option>
              <option value="logic_app">Logic App</option>
            </select>
          </div>
        </div>

        <div {...getRootProps()} className={`dropzone ${isDragActive ? 'active' : ''} ${fileName ? 'has-file' : ''}`}>
          <input {...getInputProps()} />
          {fileName ? (
            <div className="file-info">
              <FiCheck className="file-icon success" />
              <span>{fileName}</span>
            </div>
          ) : (
            <div className="dropzone-content">
              <FiUploadCloud className="upload-icon" />
              <p>Drag & drop a pipeline JSON file here</p>
              <span>or click to browse</span>
            </div>
          )}
        </div>

        <div className="form-group">
          <label>
            <FiFile /> JSON Content
          </label>
          <textarea
            value={jsonContent}
            onChange={e => setJsonContent(e.target.value)}
            placeholder='Paste your pipeline JSON here, or use the dropzone above...'
            className="form-textarea"
            rows={12}
          />
        </div>

        {error && (
          <div className="error-message">
            <FiAlertCircle /> {error}
          </div>
        )}

        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={uploading}>
            {uploading ? 'Uploading...' : 'Upload & Analyze'}
          </button>
        </div>
      </form>

      <div className="card sample-section" style={{ marginTop: 24 }}>
        <h3 className="card-title">Sample Pipelines</h3>
        <p className="text-secondary" style={{ marginBottom: 12 }}>
          Try with our sample pipeline definitions:
        </p>
        <div className="sample-buttons">
          {[
            { label: 'ADF - Customer Ingestion', type: 'adf', file: 'adf_pipeline.json' },
            { label: 'Synapse - Sales Analytics', type: 'synapse', file: 'synapse_pipeline.json' },
            { label: 'Logic App - Data Quality', type: 'logic_app', file: 'logic_app.json' },
          ].map(sample => (
            <button
              key={sample.file}
              className="btn btn-secondary"
              type="button"
              onClick={() => loadSample(sample, setName, setPipelineType, setJsonContent, setError)}
            >
              {sample.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

async function loadSample(sample, setName, setPipelineType, setJsonContent, setError) {
  try {
    const response = await api.get(`/api/samples/${sample.file}`);
    const data = response.data;
    setName(data.name || sample.label);
    setPipelineType(sample.type);
    setJsonContent(JSON.stringify(data, null, 2));
    setError('');
  } catch {
    setError('Could not load sample. Please try pasting JSON manually.');
  }
}

export default Upload;
