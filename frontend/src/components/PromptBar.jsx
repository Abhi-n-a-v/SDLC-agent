import React, { useState } from 'react';
import { Sparkles, Play, ChevronDown, ChevronUp, SlidersHorizontal } from 'lucide-react';

export default function PromptBar({ onGenerate, onValidationError, isAnalyzing, isRunning }) {
  const [idea, setIdea] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [projectName, setProjectName] = useState('');
  const [preferredStack, setPreferredStack] = useState('');
  const [budget, setBudget] = useState('');
  const [timeline, setTimeline] = useState('');
  const [teamSize, setTeamSize] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmedIdea = idea.trim();
    if (!trimmedIdea) {
      onValidationError('Please enter a software project idea to continue.');
      return;
    }

    if (/^(hi|hello|hey|hiya|howdy|good morning|good afternoon|good evening)( there)?[.!?]*$/i.test(trimmedIdea)) {
      onValidationError('Please describe the software project you want to build.');
      return;
    }

    onGenerate({
      name: projectName.trim() || trimmedIdea.slice(0, 30).trim() + ' Project',
      idea: trimmedIdea,
      preferred_stack: preferredStack.trim(),
      budget: budget.trim(),
      timeline: timeline.trim(),
      team_size: teamSize.trim(),
    });
  };

  const isBusy = isAnalyzing || isRunning;

  return (
    <div className="bg-white rounded-2xl border border-slate-200/90 shadow-sm p-2 transition-all">
      <form onSubmit={handleSubmit}>
        <div className="flex items-center gap-3 px-3 py-2">
          <div className="text-blue-500">
            <Sparkles className="w-5 h-5 stroke-[2.2]" />
          </div>

          <input
            type="text"
            value={idea}
            onChange={(e) => setIdea(e.target.value)}
            disabled={isBusy}
            placeholder="Describe your software idea..."
            className="flex-1 text-slate-800 placeholder-slate-400 text-sm md:text-base outline-none bg-transparent"
          />

          <button
            type="button"
            onClick={() => setShowAdvanced(!showAdvanced)}
            className="p-2 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors"
            title="Optional Project Constraints"
          >
            <SlidersHorizontal className="w-4 h-4" />
          </button>

          <button
            type="submit"
            disabled={isBusy}
            className={`px-5 py-2.5 rounded-xl font-medium text-sm flex items-center gap-2 shadow-sm transition-all ${
              isBusy
                ? 'bg-slate-200 text-slate-400 cursor-not-allowed'
                : 'bg-blue-600 hover:bg-blue-700 text-white active:scale-98'
            }`}
          >
            <Play className="w-4 h-4 fill-current stroke-none" />
            <span>{isAnalyzing ? 'Analyzing...' : isRunning ? 'Executing...' : 'Generate'}</span>
          </button>
        </div>

        {/* Expandable Advanced Options */}
        {showAdvanced && (
          <div className="border-t border-slate-100 mt-2 pt-3 px-3 grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-3 text-xs">
            <div>
              <label className="block text-slate-500 font-medium mb-1">Project Name (Optional)</label>
              <input
                type="text"
                value={projectName}
                onChange={(e) => setProjectName(e.target.value)}
                placeholder="e.g. Telehealth App"
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-lg text-slate-700 outline-none focus:border-blue-500"
              />
            </div>
            <div>
              <label className="block text-slate-500 font-medium mb-1">Preferred Stack</label>
              <input
                type="text"
                value={preferredStack}
                onChange={(e) => setPreferredStack(e.target.value)}
                placeholder="e.g. React, FastAPI, Postgres"
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-lg text-slate-700 outline-none focus:border-blue-500"
              />
            </div>
            <div>
              <label className="block text-slate-500 font-medium mb-1">Target Timeline</label>
              <input
                type="text"
                value={timeline}
                onChange={(e) => setTimeline(e.target.value)}
                placeholder="e.g. 3 months"
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-lg text-slate-700 outline-none focus:border-blue-500"
              />
            </div>
            <div>
              <label className="block text-slate-500 font-medium mb-1">Budget</label>
              <input
                type="text"
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                placeholder="e.g. $25k or MVP"
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-lg text-slate-700 outline-none focus:border-blue-500"
              />
            </div>
            <div>
              <label className="block text-slate-500 font-medium mb-1">Team Size</label>
              <input
                type="text"
                value={teamSize}
                onChange={(e) => setTeamSize(e.target.value)}
                placeholder="e.g. 3 developers"
                className="w-full px-2.5 py-1.5 border border-slate-200 rounded-lg text-slate-700 outline-none focus:border-blue-500"
              />
            </div>
          </div>
        )}
      </form>
    </div>
  );
}
