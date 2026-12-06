import React, { useState, useEffect } from 'react';
import { Settings, FolderKanban, Trash2, ArrowUpRight, Cpu, X, Plus } from 'lucide-react';
import { api } from '../services/api';

export default function SettingsModal({
  isOpen,
  onClose,
  onSelectProject,
  onNewProject,
  llmHealth,
}) {
  if (!isOpen) return null;

  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadProjects = async () => {
    try {
      setLoading(true);
      const list = await api.listProjects();
      setProjects(list);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProjects();
  }, [isOpen]);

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
          {/* Local LLM Diagnostics & Model Switcher */}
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
                <label className="block text-slate-500 font-medium mb-1">Select Active Model:</label>
                <select
                  value={llmHealth?.target_model || 'qwen2.5:1.5b'}
                  onChange={async (e) => {
                    const newModel = e.target.value;
                    try {
                      await api.setModel(newModel);
                      window.location.reload();
                    } catch (err) {
                      alert(`Model switch failed: ${err.message}`);
                    }
                  }}
                  className="w-full px-3 py-1.5 rounded-lg border border-slate-200 bg-white font-mono text-xs text-slate-800 outline-none focus:border-blue-500 font-bold"
                >
                  <option value="qwen2.5:1.5b">qwen2.5:1.5b (Fastest • 100% GPU Offload • ~13s)</option>
                  <option value="qwen3:4b">qwen3:4b (Heavier 4B Reasoning Model • ~60s)</option>
                </select>
                <p className="text-2xs text-slate-400 mt-1">
                  On 4GB VRAM GPUs (e.g. RTX 3050 Laptop), qwen2.5:1.5b runs entirely in VRAM without CPU bottleneck.
                </p>
              </div>

              <div className="grid grid-cols-2 gap-2 text-2xs pt-1 border-t border-slate-200">
                <div>
                  <span className="text-slate-500">Status: </span>
                  <span className="font-semibold text-emerald-600">
                    {llmHealth?.status === 'ok' ? 'Connected' : 'Standby'}
                  </span>
                </div>
                <div>
                  <span className="text-slate-500">Endpoint: </span>
                  <span className="font-mono text-slate-600">http://localhost:11434</span>
                </div>
              </div>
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
