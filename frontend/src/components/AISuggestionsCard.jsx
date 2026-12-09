import React from 'react';
import { Lightbulb, TrendingUp, ShieldCheck, Layers, Zap, Lock } from 'lucide-react';

const DEFAULT_SUGGESTIONS = [
  {
    id: 'sug-1',
    title: 'Add a Caching Layer',
    description: 'Improve performance for frequently accessed data.',
    icon: 'trend',
  },
  {
    id: 'sug-2',
    title: 'Enhance Test Coverage',
    description: 'Add integration and edge-case tests for key modules.',
    icon: 'shield',
  },
  {
    id: 'sug-3',
    title: 'Use Containerization',
    description: 'Consider Docker for consistent deployment.',
    icon: 'layers',
  },
];

export default function AISuggestionsCard({ suggestions }) {
  const displaySuggestions = suggestions && suggestions.length > 0 ? suggestions : DEFAULT_SUGGESTIONS;

  const renderIcon = (type) => {
    switch (type) {
      case 'trend':
        return (
          <div className="w-10 h-10 rounded-xl bg-emerald-50 border border-emerald-100 flex items-center justify-center text-emerald-600 shrink-0">
            <TrendingUp className="w-5 h-5 stroke-[2]" />
          </div>
        );
      case 'shield':
        return (
          <div className="w-10 h-10 rounded-xl bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shrink-0">
            <ShieldCheck className="w-5 h-5 stroke-[2]" />
          </div>
        );
      case 'speed':
        return (
          <div className="w-10 h-10 rounded-xl bg-amber-50 border border-amber-100 flex items-center justify-center text-amber-600 shrink-0">
            <Zap className="w-5 h-5 stroke-[2]" />
          </div>
        );
      case 'lock':
        return (
          <div className="w-10 h-10 rounded-xl bg-purple-50 border border-purple-100 flex items-center justify-center text-purple-600 shrink-0">
            <Lock className="w-5 h-5 stroke-[2]" />
          </div>
        );
      case 'layers':
      default:
        return (
          <div className="w-10 h-10 rounded-xl bg-indigo-50 border border-indigo-100 flex items-center justify-center text-indigo-600 shrink-0">
            <Layers className="w-5 h-5 stroke-[2]" />
          </div>
        );
    }
  };

  return (
    <div className="bg-white rounded-2xl border border-slate-200/90 shadow-sm p-6 flex flex-col justify-between h-full">
      <div>
        {/* Header */}
        <div className="flex items-center gap-2 mb-5">
          <div className="text-amber-500">
            <Lightbulb className="w-5 h-5 stroke-[2.2]" />
          </div>
          <h2 className="text-base font-bold text-slate-900 tracking-tight">
            AI Suggestions
          </h2>
        </div>

        {/* Suggestion Items */}
        <div className="space-y-3">
          {displaySuggestions.map((item, idx) => (
            <div
              key={item.id || idx}
              className="flex items-center gap-3.5 p-3 rounded-xl bg-slate-50/70 border border-slate-100 hover:border-slate-200 transition-all cursor-default"
            >
              {renderIcon(item.icon)}
              <div className="min-w-0">
                <h3 className="text-xs font-bold text-slate-900 truncate">
                  {item.title}
                </h3>
                <p className="text-xs text-slate-500 line-clamp-2 mt-0.5">
                  {item.description}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
