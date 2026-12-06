import React from 'react';
import { FileText, ChevronsRight, ExternalLink } from 'lucide-react';

export default function BottomStatusBar({
  overallProgress = 34,
  generatedArtifacts = [],
  nextStep = 'Complete design artifacts and move to development.',
  onOpenDocuments,
}) {
  // SVG circular progress calculation
  const radius = 24;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (overallProgress / 100) * circumference;

  const artifactsLabel =
    generatedArtifacts.length > 0
      ? generatedArtifacts.join(', ')
      : 'Requirements (MD), Analysis Report (MD)';

  return (
    <div className="bg-white rounded-2xl border border-slate-200/90 shadow-sm p-4 px-6 flex flex-col md:flex-row items-center justify-between gap-4 md:gap-8">
      {/* 1. Circular Progress Meter */}
      <div className="flex items-center gap-3 shrink-0">
        <div className="relative w-14 h-14 flex items-center justify-center">
          <svg className="w-14 h-14 transform -rotate-90">
            <circle
              cx="28"
              cy="28"
              r={radius}
              stroke="currentColor"
              strokeWidth="4"
              fill="transparent"
              className="text-slate-100"
            />
            <circle
              cx="28"
              cy="28"
              r={radius}
              stroke="currentColor"
              strokeWidth="4"
              fill="transparent"
              strokeDasharray={circumference}
              strokeDashoffset={strokeDashoffset}
              strokeLinecap="round"
              className="text-blue-600 transition-all duration-700 ease-out"
            />
          </svg>
          <span className="absolute text-xs font-bold text-slate-800">
            {overallProgress}%
          </span>
        </div>
      </div>

      {/* Vertical Divider */}
      <div className="hidden md:block w-px h-10 bg-slate-200" />

      {/* 2. Artifacts Generated */}
      <div className="flex items-center gap-3.5 flex-1 min-w-0">
        <div className="w-10 h-10 rounded-xl bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shrink-0">
          <FileText className="w-5 h-5 stroke-[2]" />
        </div>
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <h3 className="text-xs font-bold text-slate-900">
              Artifacts Generated
            </h3>
            {onOpenDocuments && (
              <button
                onClick={onOpenDocuments}
                className="text-2xs text-blue-600 hover:text-blue-700 font-semibold flex items-center gap-0.5 hover:underline"
              >
                View Docs <ExternalLink className="w-2.5 h-2.5" />
              </button>
            )}
          </div>
          <p className="text-xs text-slate-500 truncate mt-0.5" title={artifactsLabel}>
            {artifactsLabel}
          </p>
        </div>
      </div>

      {/* Vertical Divider */}
      <div className="hidden md:block w-px h-10 bg-slate-200" />

      {/* 3. Next Step */}
      <div className="flex items-center gap-3.5 flex-1 min-w-0">
        <div className="w-10 h-10 rounded-xl bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shrink-0">
          <ChevronsRight className="w-5 h-5 stroke-[2.2]" />
        </div>
        <div className="min-w-0">
          <h3 className="text-xs font-bold text-slate-900">
            Next Step
          </h3>
          <p className="text-xs text-slate-500 truncate mt-0.5" title={nextStep}>
            {nextStep}
          </p>
        </div>
      </div>
    </div>
  );
}
