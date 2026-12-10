/**
 * DataPilot AI — API Client
 */

const API = {
  baseUrl: '',

  async request(method, path, data = null) {
    const options = {
      method,
      headers: { 'Content-Type': 'application/json' },
    };
    if (data) options.body = JSON.stringify(data);

    try {
      const response = await fetch(`${this.baseUrl}${path}`, options);
      if (!response.ok) {
        const err = await response.json().catch(() => ({ detail: 'Request failed' }));
        throw new Error(err.detail || `HTTP ${response.status}`);
      }
      return await response.json();
    } catch (error) {
      console.error(`API Error [${method} ${path}]:`, error);
      throw error;
    }
  },

  // Data endpoints
  async uploadDataset(file) {
    const formData = new FormData();
    formData.append('file', file);
    const response = await fetch(`${this.baseUrl}/api/data/upload`, {
      method: 'POST',
      body: formData,
    });
    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'Upload failed' }));
      throw new Error(err.detail);
    }
    return await response.json();
  },

  getSampleDatasets() { return this.request('GET', '/api/data/samples'); },
  loadSampleDataset(name) { return this.request('POST', `/api/data/samples/${name}`); },
  getEDA(datasetId) { return this.request('GET', `/api/data/${datasetId}/eda`); },
  getColumns(datasetId) { return this.request('GET', `/api/data/${datasetId}/columns`); },
  getPreview(datasetId, rows = 20) { return this.request('GET', `/api/data/${datasetId}/preview?rows=${rows}`); },

  // Data quality / profiling / validation (Phase 2A — wraps existing backend endpoints)
  getDatasetQuality(datasetId) {
    return this.request('POST', `/api/quality/dataset/${encodeURIComponent(datasetId)}`);
  },
  getDatasetProfile(datasetId) {
    return this.request('POST', `/api/profiling/dataset/${encodeURIComponent(datasetId)}`);
  },
  validateDataset(datasetId) {
    return this.request('POST', `/api/validation/dataset/${encodeURIComponent(datasetId)}`);
  },

  // Model endpoints
  trainModel(config) { return this.request('POST', '/api/models/train', config); },
  getAvailableModels(problemType = 'classification') {
    return this.request('GET', `/api/models/available?problem_type=${encodeURIComponent(problemType)}`);
  },
  detectProblemType(datasetId, targetColumn = null) {
    let path = `/api/models/detect?dataset_id=${encodeURIComponent(datasetId)}`;
    if (targetColumn) path += `&target_column=${encodeURIComponent(targetColumn)}`;
    return this.request('GET', path);
  },
  compareModels(config) { return this.request('POST', '/api/models/compare', config); },

  // Experiment endpoints
  getExperiments() { return this.request('GET', '/api/experiments'); },
  getExperiment(id) { return this.request('GET', `/api/experiments/${id}`); },
  deleteExperiment(id) { return this.request('DELETE', `/api/experiments/${id}`); },

  // Pipeline endpoints
  executePipeline(config) { return this.request('POST', '/api/pipeline/execute', config); },

  // Copilot endpoints
  chatCopilot(message, context = {}) {
    // History is sent both top-level (legacy contract) and inside context.
    return this.request('POST', '/api/copilot/chat', {
      message,
      context,
      messages: context.messages || [],
    });
  },
  getDocuments() { return this.request('GET', '/api/copilot/documents'); },

  // Dashboard
  getDashboardStats() { return this.request('GET', '/api/dashboard/stats'); },

  // Explainability (Phase 3)
  getGlobalExplanation(modelId, datasetId) {
    return this.request('POST', `/api/explainability/${encodeURIComponent(modelId)}/global`, { dataset_id: datasetId });
  },
  getLocalExplanation(modelId, datasetId, sampleIndex = 0) {
    return this.request('POST', `/api/explainability/${encodeURIComponent(modelId)}/local`, { dataset_id: datasetId, sample_index: sampleIndex });
  },

  // Reports (Phase 3) — JSON comes back as data; PDF is downloaded directly via its URL.
  getJsonReport(datasetId, modelId = null) {
    const q = modelId ? `?model_id=${encodeURIComponent(modelId)}` : '';
    return this.request('GET', `/api/reports/json/${encodeURIComponent(datasetId)}${q}`);
  },
  pdfReportUrl(datasetId, modelId = null) {
    const q = modelId ? `?model_id=${encodeURIComponent(modelId)}` : '';
    return `${this.baseUrl}/api/reports/pdf/${encodeURIComponent(datasetId)}${q}`;
  },

  // AutoML (Phase 3)
  runAutoML(config) { return this.request('POST', '/api/automl/run', config); },
  getAutoMLResult(runId) { return this.request('GET', `/api/automl/${encodeURIComponent(runId)}`); },

  // Business dashboard (Phase 3)
  getBusinessDecision(datasetId, modelId = null) {
    const q = modelId ? `?model_id=${encodeURIComponent(modelId)}` : '';
    return this.request('GET', `/api/business-dashboard/decision/${encodeURIComponent(datasetId)}${q}`);
  },
};
