const API_BASE = '/api';

async function throwResponseError(response, fallbackMessage) {
  const error = await response.json().catch(() => ({}));
  throw new Error(error.detail || fallbackMessage);
}

export const api = {
  async getHealth() {
    const res = await fetch(`${API_BASE}/health`);
    if (!res.ok) throw new Error('Failed to fetch health');
    return res.json();
  },

  async setModel(modelName) {
    const res = await fetch(`${API_BASE}/settings/model`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model: modelName }),
    });
    if (!res.ok) await throwResponseError(res, 'Failed to set model');
    return res.json();
  },

  async getOllamaModels() {
    const res = await fetch(`${API_BASE}/settings/models`);
    if (!res.ok) await throwResponseError(res, 'Failed to list Ollama models');
    return res.json();
  },

  async testOllamaConnection() {
    const res = await fetch(`${API_BASE}/settings/model/test`);
    if (!res.ok) await throwResponseError(res, 'Failed to test Ollama connection');
    return res.json();
  },

  async listProjects() {
    const res = await fetch(`${API_BASE}/projects`);
    if (!res.ok) throw new Error('Failed to list projects');
    return res.json();
  },

  async createProject(data) {
    const res = await fetch(`${API_BASE}/projects`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to create project');
    }
    return res.json();
  },

  async getProject(projectId) {
    const res = await fetch(`${API_BASE}/projects/${projectId}`);
    if (!res.ok) throw new Error('Failed to get project');
    return res.json();
  },

  async deleteProject(projectId) {
    const res = await fetch(`${API_BASE}/projects/${projectId}`, {
      method: 'DELETE',
    });
    if (!res.ok) throw new Error('Failed to delete project');
    return res.json();
  },

  async analyzePrompt(projectId) {
    const res = await fetch(`${API_BASE}/projects/${projectId}/analyze`, {
      method: 'POST',
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to analyze prompt');
    }
    return res.json();
  },

  async getClarifications(projectId) {
    const res = await fetch(`${API_BASE}/projects/${projectId}/clarifications`);
    if (!res.ok) return null;
    return res.json();
  },

  async executeWorkflow(projectId, clarifications = null) {
    const res = await fetch(`${API_BASE}/projects/${projectId}/execute`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ clarifications }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Failed to execute workflow');
    }
    return res.json();
  },

  async executeSingleAgent(projectId, agentName) {
    const res = await fetch(`${API_BASE}/projects/${projectId}/agent/${agentName}`, {
      method: 'POST',
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to execute agent ${agentName}`);
    }
    return res.json();
  },

  async getDocuments(projectId) {
    const res = await fetch(`${API_BASE}/projects/${projectId}/documents`);
    if (!res.ok) throw new Error('Failed to get documents');
    return res.json();
  },

  async updateDocument(projectId, docType, markdownText, contentJson = null) {
    const res = await fetch(`${API_BASE}/projects/${projectId}/documents/${docType}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ markdown_text: markdownText, content_json: contentJson }),
    });
    if (!res.ok) throw new Error('Failed to update document');
    return res.json();
  },

  getExportUrl(projectId, docType, format) {
    return `${API_BASE}/projects/${projectId}/export/${docType}/${format}`;
  },

  getExportAllUrl(projectId, format) {
    return `${API_BASE}/projects/${projectId}/export-all/${format}`;
  },

  async exportDocument(projectId, docType, format, diagrams) {
    const res = await fetch(this.getExportUrl(projectId, docType, format), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ diagrams }),
    });
    if (!res.ok) await throwResponseError(res, 'Failed to export document');
    return res.blob();
  },

  async exportAllDocuments(projectId, format, diagrams) {
    const res = await fetch(this.getExportAllUrl(projectId, format), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ diagrams }),
    });
    if (!res.ok) await throwResponseError(res, 'Failed to export SDLC dossier');
    return res.blob();
  },

  async getExecutions(projectId) {
    const res = await fetch(`${API_BASE}/projects/${projectId}/executions`);
    if (!res.ok) throw new Error('Failed to get executions');
    return res.json();
  },
};
