import React, { useState } from 'react';
import { HelpCircle, ArrowRight, Check, X, Sparkles } from 'lucide-react';

export default function ClarificationModal({
  isOpen,
  analysis,
  onProceed,
  onCancel,
  isExecuting,
}) {
  if (!isOpen || !analysis) return null;

  const [answers, setAnswers] = useState(() => {
    const initial = {};
    (analysis.clarification_questions || []).forEach((q) => {
      initial[q.id] = q.recommended_answer || (q.options && q.options[0]) || '';
    });
    return initial;
  });

  const handleSelectOption = (qId, optionVal) => {
    setAnswers((prev) => ({ ...prev, [qId]: optionVal }));
  };

  const handleCustomInput = (qId, text) => {
    setAnswers((prev) => ({ ...prev, [qId]: text }));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    onProceed(answers);
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200/80 max-w-2xl w-full max-h-[90vh] flex flex-col overflow-hidden animate-in fade-in zoom-in-95 duration-200">
        {/* Header */}
        <div className="p-5 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-blue-600 flex items-center justify-center text-white shadow-2xs">
              <Sparkles className="w-5 h-5 stroke-[2.2]" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">
                SDLC Clarification & Alignment
              </h2>
              <p className="text-xs text-slate-500 font-medium">
                Domain: <span className="font-semibold text-blue-600">{analysis.domain || 'Software System'}</span>
              </p>
            </div>
          </div>
          <button
            onClick={onCancel}
            disabled={isExecuting}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content / Questions */}
        <div className="p-6 overflow-y-auto space-y-6 flex-1 text-slate-800">
          <div className="p-3.5 rounded-xl bg-blue-50/70 border border-blue-100/80 text-xs text-blue-900 leading-relaxed">
            <span className="font-bold">Project Summary:</span> {analysis.project_summary}
          </div>

          <div>
            <h3 className="text-xs font-bold text-slate-500 uppercase tracking-wider mb-3">
              Clarification Questions ({analysis.clarification_questions?.length || 0})
            </h3>

            <div className="space-y-4">
              {(analysis.clarification_questions || []).map((q, idx) => {
                const currentAnswer = answers[q.id] || '';
                return (
                  <div
                    key={q.id || idx}
                    className="p-4 rounded-xl border border-slate-200 bg-white hover:border-slate-300 transition-all"
                  >
                    <div className="flex items-start gap-2.5 mb-2.5">
                      <HelpCircle className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />
                      <p className="text-xs font-bold text-slate-900 leading-snug">
                        {q.question}
                      </p>
                    </div>

                    {/* Predefined Option Pills */}
                    {q.options && q.options.length > 0 && (
                      <div className="flex flex-wrap gap-2 mb-2.5">
                        {q.options.map((opt, optIdx) => {
                          const isSelected = currentAnswer === opt;
                          const isRec = opt === q.recommended_answer;
                          return (
                            <button
                              key={optIdx}
                              type="button"
                              onClick={() => handleSelectOption(q.id, opt)}
                              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all flex items-center gap-1.5 ${
                                isSelected
                                  ? 'bg-blue-600 text-white shadow-2xs'
                                  : 'bg-slate-100 hover:bg-slate-200 text-slate-700'
                              }`}
                            >
                              {isSelected && <Check className="w-3 h-3 stroke-[2.5]" />}
                              <span>{opt}</span>
                              {isRec && !isSelected && (
                                <span className="text-2xs text-blue-600 font-bold ml-1">(Rec)</span>
                              )}
                            </button>
                          );
                        })}
                      </div>
                    )}

                    {/* Custom text answer input */}
                    <input
                      type="text"
                      value={currentAnswer}
                      onChange={(e) => handleCustomInput(q.id, e.target.value)}
                      placeholder="Or specify custom requirement..."
                      className="w-full px-3 py-1.5 rounded-lg border border-slate-200 text-xs text-slate-800 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500/20"
                    />
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Footer Actions */}
        <div className="p-4 border-t border-slate-100 bg-slate-50/50 flex items-center justify-between">
          <button
            type="button"
            onClick={() => onProceed({})}
            disabled={isExecuting}
            className="text-xs font-semibold text-slate-500 hover:text-slate-800 px-3 py-2"
          >
            Skip & Use Defaults
          </button>

          <button
            type="button"
            onClick={handleSubmit}
            disabled={isExecuting}
            className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-medium text-xs flex items-center gap-2 shadow-sm transition-all"
          >
            <span>{isExecuting ? 'Starting Multi-Agent Workflow...' : 'Confirm & Execute Multi-Agent System'}</span>
            <ArrowRight className="w-4 h-4 stroke-[2]" />
          </button>
        </div>
      </div>
    </div>
  );
}
