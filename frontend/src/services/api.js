import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
});

// Pipeline endpoints
export const uploadPipeline = (data) => api.post('/api/pipelines', data);
export const listPipelines = () => api.get('/api/pipelines');
export const getPipeline = (id) => api.get(`/api/pipelines/${id}`);
export const deletePipeline = (id) => api.delete(`/api/pipelines/${id}`);
export const getPipelineDAG = (id) => api.get(`/api/pipelines/${id}/dag`);
export const analyzePipeline = (id) => api.get(`/api/pipelines/${id}/analyze`);
export const optimizePipeline = (id) => api.get(`/api/pipelines/${id}/optimize`);
export const exportPipeline = (id) => api.get(`/api/pipelines/${id}/export`);
export const getCostAnalysis = (id) => api.get(`/api/pipelines/${id}/costs`);
export const debugPipelineError = (id, data) => api.post(`/api/pipelines/${id}/debug`, data);

// Chat endpoints
export const createChatSession = (data) => api.post('/api/chat/sessions', data);
export const listChatSessions = () => api.get('/api/chat/sessions');
export const getChatMessages = (sessionId) => api.get(`/api/chat/sessions/${sessionId}/messages`);
export const sendChatMessage = (sessionId, data) => api.post(`/api/chat/sessions/${sessionId}/messages`, data);
export const debugPipeline = (data, pipelineId) =>
  api.post(`/api/chat/debug${pipelineId ? `?pipeline_id=${pipelineId}` : ''}`, data);

// Code generation
export const generateCode = (data) => api.post('/api/codegen', data);

// Compare
export const comparePipelines = (data) => api.post('/api/compare', data);

// Analysis
export const analyzePerformance = (data) => api.post('/api/analysis/performance', data);
export const debugError = (data) => api.post('/api/analysis/debug', data);

export default api;
