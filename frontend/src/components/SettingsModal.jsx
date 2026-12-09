import React, { useState, useEffect, useCallback } from 'react';
import { Settings, FolderKanban, Trash2, ArrowUpRight, Cpu, X, Plus } from 'lucide-react';
import { api } from '../services/api';

export default function SettingsModal({
  isOpen,
  onClose,
  onSelectProject,
  onNewProject,
  llmHealth,
  onModelStatusChange,
}) {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [availableModels, setAvailableModels] = useState([]);
  const [modelStatus, setModelStatus] = useState(llmHealth || null);
  const [selectedModel, setSelectedModel] = useState(llmHealth?.target_model || '');
  const [modelsLoading, setModelsLoading] = useState(true);
  const [testingConnection, setTestingConnection] = useState(false);
  const [savingModel, setSavingModel] = useState(false);
  const [modelError, setModelError] = useState('');

  const applyModelStatus = useCallback((status) => {
    setModelStatus(status);
    setAvailableModels(status.models || []);
    setSelectedModel(status.target_model || '');
    setModelError('');
    onModelStatusChange?.(status);
  }, [onModelStatusChange]);

  const refreshModels = useCallback(async (showLoading = true) => {
    if (showLoading) setModelsLoading(true);
    try {
      applyModelStatus(await api.getOllamaModels());
    } catch (err) {
      const disconnectedStatus = {
        status: 'unreachable',
        connection_status: 'disconnected',
        target_model: selectedModel || null,
        models: [],
        available_models: [],
        model_present: false,
        model_available: false,
        message: 'Cannot connect to Ollama. Start the Ollama Desktop application and try again.',
      };
      setModelStatus(disconnectedStatus);
      setAvailableModels([]);
      setModelError(err.message || 'Could not retrieve models from Ollama.');
      onModelStatusChange?.(disconnectedStatus);
    } finally {
      setModelsLoading(false);
    }
  }, [applyModelStatus, onModelStatusChange, selectedModel]);

  const testConnection = useCallback(async () => {
    setTestingConnection(true);
    try {
      applyModelStatus(await api.testOllamaConnection());
    } catch (err) {
      const disconnectedStatus = {
        status: 'unreachable',
        connection_status: 'disconnected',
        target_model: selectedModel || null,
        models: [],
        available_models: [],
        model_present: false,
        model_available: false,
        message: 'Cannot connect to Ollama. Start the Ollama Desktop application and try again.',
      };
      setModelStatus(disconnectedStatus);
      setModelError(err.message || 'Could not connect to Ollama Desktop.');
      onModelStatusChange?.(disconnectedStatus);
    } finally {
      setTestingConnection(false);
    }
  }, [applyModelStatus, onModelStatusChange, selectedModel]);

  const handleModelChange = useCallback(async (event) => {
    const modelName = event.target.value;
    if (!modelName) return;

    setSavingModel(true);
    setModelError('');
    try {
      const result = await api.setModel(modelName);
      setSelectedModel(result.model);
      const updatedStatus = {
        ...(modelStatus || {}),
        status: 'ok',
        connection_status: 'connected',
        model_present: true,
        model_available: true,
        target_model: result.model,
        message: null,
      };
      setModelStatus(updatedStatus);
      onModelStatusChange?.(updatedStatus);
    } catch (err) {
      await refreshModels();
      setModelError(err.message || 'Unable to select this Ollama model.');
    } finally {
      setSavingModel(false);
    }
  }, [modelStatus, onModelStatusChange, refreshModels]);

  useEffect(() => {
    if (!isOpen) return;
    let active = true;
    api.listProjects()
      .then((list) => {
        if (active) setProjects(list);
      })
      .catch((err) => console.error(err))
      .finally(() => {
        if (active) setLoading(false);
      });
    api.getOllamaModels()
      .then((status) => {
        if (active) applyModelStatus(status);
      })
      .catch((err) => {
        if (!active) return;
        const disconnectedStatus = {
          status: 'unreachable',
          connection_status: 'disconnected',
          target_model: selectedModel || null,
          models: [],
          available_models: [],
          model_present: false,
          model_available: false,
          message: 'Cannot connect to Ollama. Start the Ollama Desktop application and try again.',
        };
        setModelStatus(disconnectedStatus);
        setAvailableModels([]);
        setModelError(err.message || 'Could not retrieve models from Ollama.');
        onModelStatusChange?.(disconnectedStatus);
      })
      .finally(() => {
        if (active) setModelsLoading(false);
      });
    return () => {
      active = false;
    };
  }, [isOpen, applyModelStatus, onModelStatusChange, selectedModel]);

  if (!isOpen) return null;

  const connectionStatus =
    modelStatus?.connection_status ||
    (modelStatus?.status === 'ok' ? 'connected' : 'disconnected');
  const connectionLabel =
    connectionStatus === 'connected'
      ? 'Connected'
      : connectionStatus === 'model_unavailable'
        ? 'Model unavailable'
        : 'Disconnected';
  const connectionClasses =
    connectionStatus === 'connected'
      ? 'bg-emerald-100 text-emerald-800'
      : 'bg-rose-100 text-rose-800';
  const selectedModelIsInstalled = availableModels.some(
    (model) => model.name === selectedModel,
  );

  const handleDelete = async (id, e) => {
    e.stopPropagation();
    if (!window.confirm('Are you sure you want to delete this project and all its generated documents?')) {
      return;
    }
    try {
      await api.deleteProject(id);
      setProjects((prev) => prev.filter((p) => p.id !== id));
    } catch (err) {
      alert(`Delete error: ${err.message}`);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4 animate-in fade-in duration-200">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200/90 max-w-xl w-full max-h-[85vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="p-4 px-6 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
          <div className="flex items-center gap-2.5">
            <Settings className="w-5 h-5 text-slate-700" />
            <h2 className="text-base font-bold text-slate-900">
              Settings & Project History
            </h2>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 overflow-y-auto space-y-6 flex-1 text-slate-800">
          {/* Local LLM Diagnostics & Model Selector */}
          <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/60">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                <Cpu className="w-4 h-4 text-blue-600" />
                <h3 className="text-xs font-bold text-slate-900 uppercase tracking-wider">
                  Local LLM Engine (Ollama)
                </h3>
              </div>
              <span className="text-2xs font-semibold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
                100% Offline
              </span>
            </div>

            <div className="space-y-3 mt-3 text-xs">
              <div>
                <label htmlFor="ollama-model" className="block text-slate-500 font-medium mb-1">
                  Installed Ollama models:
                </label>
                <select
                  id="ollama-model"
                  value={selectedModel}
                  onChange={handleModelChange}
                  disabled={savingModel || modelsLoading || availableModels.length === 0}
                  className="w-full px-3 py-1.5 rounded-lg border border-slate-200 bg-white font-mono text-xs text-slate-800 outline-none focus:border-blue-500 font-bold"
                >
                  {!selectedModel && (
                    <option value="" disabled>
                      {modelsLoading ? 'Loading installed models...' : 'Select an installed model'}
                    </option>
                  )}
                  {selectedModel && !selectedModelIsInstalled && (
                    <option value={selectedModel} disabled>
                      {selectedModel} (unavailable)
                    </option>
                  )}
                  {availableModels.map((model) => {
                    const details = model.details || {};
                    const information = [
                      details.parameter_size,
                      details.quantization_level,
                      model.size
                        ? `${(model.size / (1024 ** 3)).toFixed(1)} GB`
                        : null,
                    ].filter(Boolean);
                    return (
                      <option key={model.name} value={model.name}>
                        {model.name}{information.length ? ` · ${information.join(' · ')}` : ''}
                      </option>
                    );
                  })}
                </select>
                <p className="text-2xs text-slate-500 mt-1">
                  Current model: <span className="font-mono font-semibold">{selectedModel || 'None selected'}</span>
                  {savingModel ? ' · Saving...' : ''}
                </p>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 pt-3">
                <div className="flex items-center gap-2">
                  <span className="text-slate-500">Ollama:</span>
                  <span className={`font-semibold rounded-full px-2 py-0.5 ${connectionClasses}`}>
                    {connectionLabel}
                  </span>
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={testConnection}
                    disabled={testingConnection}
                    className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-2xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                  >
                    {testingConnection ? 'Testing...' : 'Test Connection'}
                  </button>
                  <button
                    type="button"
                    onClick={() => refreshModels()}
                    disabled={modelsLoading}
                    className="rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1.5 text-2xs font-semibold text-blue-700 hover:bg-blue-100 disabled:opacity-50"
                  >
                    {modelsLoading ? 'Refreshing...' : 'Refresh Models'}
                  </button>
                </div>
              </div>
              <p className="text-2xs text-slate-500">
                {modelStatus?.message ||
                  (connectionStatus === 'disconnected'
                    ? 'Start the Ollama Desktop application, then test the connection.'
                    : `Local endpoint: ${llmHealth?.base_url || 'http://localhost:11434'}`)}
              </p>
              {modelError && (
                <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-2xs text-rose-700">
                  {modelError}
                </p>
              )}
            </div>
          </div>

          {/* Project History */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <FolderKanban className="w-4 h-4 text-slate-600" />
                <h3 className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                  Previous Projects ({projects.length})
                </h3>
              </div>
              <button
                onClick={() => {
                  onNewProject();
                  onClose();
                }}
                className="text-xs text-blue-600 hover:text-blue-700 font-bold flex items-center gap-1"
              >
                <Plus className="w-3.5 h-3.5" /> New Project
              </button>
            </div>

            {loading ? (
              <div className="p-6 text-center text-xs text-slate-400">Loading projects...</div>
            ) : projects.length === 0 ? (
              <div className="p-8 text-center text-xs text-slate-400 border border-dashed border-slate-200 rounded-xl">
                No saved projects found. Enter a project idea on the dashboard to begin!
              </div>
            ) : (
              <div className="space-y-2">
                {projects.map((proj) => (
                  <div
                    key={proj.id}
                    onClick={() => {
                      onSelectProject(proj.id);
                      onClose();
                    }}
                    className="p-3.5 rounded-xl border border-slate-200 hover:border-blue-400 hover:bg-blue-50/20 transition-all cursor-pointer flex items-center justify-between group"
                  >
                    <div className="min-w-0 pr-3">
                      <div className="flex items-center gap-2">
                        <h4 className="text-xs font-bold text-slate-900 group-hover:text-blue-600 truncate">
                          {proj.name}
                        </h4>
                        <span className="text-2xs px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 uppercase font-medium">
                          {proj.status}
                        </span>
                      </div>
                      <p className="text-xs text-slate-500 truncate mt-0.5">
                        {proj.idea}
                      </p>
                      <span className="text-2xs text-slate-400">
                        {new Date(proj.created_at).toLocaleDateString()}
                      </span>
                    </div>

                    <div className="flex items-center gap-1 shrink-0">
                      <button
                        onClick={(e) => handleDelete(proj.id, e)}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition-colors"
                        title="Delete project"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                      <ArrowUpRight className="w-4 h-4 text-slate-300 group-hover:text-blue-600" />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
