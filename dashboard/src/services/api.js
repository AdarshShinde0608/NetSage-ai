import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
  timeout: 60000,
});

api.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const msg = err.response?.data?.detail || err.response?.data?.error || err.message || 'Network error';
    return Promise.reject(new Error(msg));
  }
);

export const chatApi = {
  start: (symptom, topology, caseId, model, skillLevel) =>
    api.post('/chat/start', {
      symptom,
      topology,
      case_id: caseId,
      model,
      skill_level: skillLevel,
    }),
  sendMessage: (caseId, message, evidence, device, command, model, skillLevel, topologyContext) =>
    api.post('/chat/message', {
      case_id: caseId,
      message,
      evidence,
      device,
      command,
      model,
      skill_level: skillLevel,
      topology_context: topologyContext,
    }),
  send: (message, history, caseContext, model) =>
    api.post('/chat/message', {
      case_id: caseContext?.case_id || 'NET-CHAT-SESSION',
      message,
      model,
    }),
  submitEvidence: (caseId, rawOutput, device, command) =>
    api.post('/evidence', {
      case_id: caseId,
      raw_output: rawOutput,
      device,
      command,
    }),
  getNextQuestion: (caseId) => api.post('/analysis/next-question', { case_id: caseId }),
  diagnose: (caseId) => api.post('/analysis/diagnose', { case_id: caseId }),
  review: (caseId, decision, editedDiagnosis, reason, reviewer) =>
    api.post(`/cases/${caseId}/review`, {
      decision,
      edited_diagnosis: editedDiagnosis,
      reason,
      reviewer,
    }),
  verify: (caseId, output, command) =>
    api.post(`/cases/${caseId}/verification`, {
      output,
      command,
    }),
  getCase: (caseId) => api.get(`/cases/${caseId}`),
};

export const casesApi = {
  list: (params) => api.get('/cases', { params }),
  get: (id) => api.get(`/cases/${id}`),
  create: (data) => api.post('/cases', data),
  submitEvidence: (id, data) => api.post('/evidence', { ...data, case_id: id }),
  normalizeEvidence: (data) => api.post('/evidence/normalize', data),
  runRules: (id) => api.post(`/cases/${id}/rules`),
  diagnose: (id) => api.post(`/cases/${id}/diagnose`),
  submitReview: (id, data) => api.post(`/cases/${id}/review`, data),
  verify: (id, data) => api.post(`/cases/${id}/verification`, data),
};

export const reviewApi = {
  submit: (caseId, body) => api.post(`/cases/${caseId}/review`, body),
  get: (caseId) => api.get(`/cases/${caseId}`),
  list: (params) => api.get('/cases', { params }),
  verify: (caseId, body) => api.post(`/cases/${caseId}/verification`, body),
};

export const dashboardApi = {
  summary: () => api.get('/dashboard/summary'),
  stats: () => api.get('/dashboard/summary'),
  responsibleAi: () => api.get('/dashboard/responsible-ai'),
  auditLogs: (params) => api.get('/dashboard/responsible-ai', { params }),
};

export const pktApi = {
  analyze: (formData) => api.post('/pkt/analyze', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  remediate: (formData) => api.post('/pkt/remediate', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    responseType: 'blob'
  }),
  downloadScript: (fixSteps) => api.post('/pkt/script', { fix_steps: fixSteps }, {
    responseType: 'blob'
  }),
};

export default api;
