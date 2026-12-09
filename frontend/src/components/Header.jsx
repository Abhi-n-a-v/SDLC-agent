import React from 'react';
import { Layers, Settings } from 'lucide-react';

export default function Header({ onOpenSettings, llmHealth }) {
  const modelName = llmHealth?.target_model || 'No model selected';
  const connectionStatus =
    llmHealth?.connection_status ||
    (llmHealth?.status === 'ok' ? 'connected' : 'disconnected');
  const statusLabel =
    connectionStatus === 'connected'
      ? 'Connected'
      : connectionStatus === 'model_unavailable'
        ? 'Model unavailable'
        : 'Disconnected';
  const statusClasses =
    connectionStatus === 'connected'
      ? 'bg-emerald-50 border-emerald-200/70 text-emerald-700'
      : 'bg-rose-50 border-rose-200/70 text-rose-700';
  const indicatorClasses =
    connectionStatus === 'connected' ? 'bg-emerald-500' : 'bg-rose-500';

  return (
    <header className="flex items-center justify-between py-4 px-2">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center text-white shadow-sm shadow-blue-200">
          <Layers className="w-6 h-6 stroke-[2.2]" />
        </div>
        <div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
            AI SDLC Assistant
          </h1>
          <p className="text-xs text-slate-500 font-medium">
            Turn a software idea into a complete SDLC workflow
          </p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full border text-xs font-semibold shadow-2xs ${statusClasses}`}>
          <span className={`w-2 h-2 rounded-full ${indicatorClasses}`} />
          <span>Ollama {statusLabel} · {modelName}</span>
        </div>

        <button
          onClick={onOpenSettings}
          title="Project History & Settings"
          className="p-2 rounded-xl text-slate-500 hover:text-slate-800 hover:bg-white border border-transparent hover:border-slate-200 transition-all shadow-2xs"
        >
          <Settings className="w-5 h-5 stroke-[1.8]" />
        </button>
      </div>
    </header>
  );
}
