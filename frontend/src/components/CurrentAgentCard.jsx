import React from 'react';
import { Code2, CheckCircle2, Circle, Loader2, Sparkles, FileText, Compass, ShieldCheck } from 'lucide-react';

const AGENT_CONFIGS = {
  'Requirement Agent': {
    icon: Sparkles,
    subtitle: 'Synthesizing project idea into formal IEEE 830 SRS specification...',
    steps: [
      'Analyze project idea & scope',
      'Identify actors & stakeholders',
      'Define functional requirements (FR)',
      'Specify non-functional requirements (NFR)',
      'Synthesize complete SRS document',
    ],
  },
  'Planning Agent': {
    icon: Compass,
    subtitle: 'Building Work Breakdown Structure, timeline, and risk matrix...',
    steps: [
      'Deconstruct WBS tasks & subtasks',
      'Establish requirement-to-task traceability',
      'Define milestone roadmap & deliverables',
      'Formulate risk matrix & mitigations',
      'Allocate team resources & schedule',
    ],
  },
  'Design Agent': {
    icon: Code2,
    subtitle: 'Creating system architecture and design artifacts...',
    steps: [
      'Analyze requirements & constraints',
      'Identify modules & components',
      'Generate architecture diagram',
      'Design database schema & relations',
      'Prepare API contracts & endpoints',
    ],
  },
  'Manager Agent': {
    icon: ShieldCheck,
    subtitle: 'Conducting cross-artifact quality & consistency audit...',
    steps: [
      'Verify requirement coverage in plan & design',
      'Check architectural consistency & constraints',
      'Detect contradictory timelines or technologies',
      'Audit unmapped tasks & entities',
      'Produce Manager Validation Report',
    ],
  },
};

export default function CurrentAgentCard({ currentAgent, agentStatus, progressPercent, currentStep }) {
  const agentName = currentAgent || 'Design Agent';
  const config = AGENT_CONFIGS[agentName] || AGENT_CONFIGS['Design Agent'];
  const IconComponent = config.icon;

  const isRunning = agentStatus === 'running';
  const isCompleted = agentStatus === 'completed';
  const isFailed = agentStatus === 'failed';

  // Determine active step index based on progress percent
  const steps = config.steps;
  const numSteps = steps.length;
  let activeIndex = 0;
  if (isCompleted) {
    activeIndex = numSteps;
  } else if (isRunning) {
    activeIndex = Math.min(Math.floor((progressPercent / 100) * numSteps), numSteps - 1);
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200/90 shadow-sm p-6 flex flex-col justify-between h-full">
      <div>
        {/* Top Header */}
        <div className="flex items-center justify-between mb-4">
          <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
            Current Agent
          </span>
          <div
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${
              isRunning
                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200/80'
                : isCompleted
                ? 'bg-blue-50 text-blue-700 border border-blue-200/80'
                : isFailed
                ? 'bg-rose-50 text-rose-700 border border-rose-200/80'
                : 'bg-slate-100 text-slate-600'
            }`}
          >
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                isRunning
                  ? 'bg-emerald-500 animate-pulse'
                  : isCompleted
                  ? 'bg-blue-600'
                  : isFailed
                  ? 'bg-rose-600'
                  : 'bg-slate-400'
              }`}
            />
            <span className="capitalize">{agentStatus || 'Idle'}</span>
          </div>
        </div>

        {/* Agent Info Row */}
        <div className="flex items-center gap-4 mb-5">
          <div className="w-12 h-12 rounded-2xl bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shrink-0">
            <IconComponent className="w-6 h-6 stroke-[2]" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              {agentName}
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              {currentStep || config.subtitle}
            </p>
          </div>
        </div>

        {/* Progress Bar */}
        <div className="flex items-center gap-4 mb-6">
          <div className="flex-1 bg-slate-100 rounded-full h-2 overflow-hidden">
            <div
              className="bg-blue-600 h-full rounded-full transition-all duration-500 ease-out"
              style={{ width: `${progressPercent || 0}%` }}
            />
          </div>
          <span className="text-sm font-bold text-slate-800 tabular-nums">
            {progressPercent || 0}%
          </span>
        </div>

        {/* Checklist */}
        <div className="space-y-2.5">
          {steps.map((stepText, idx) => {
            const stepDone = isCompleted || idx < activeIndex;
            const stepActive = isRunning && idx === activeIndex;

            return (
              <div
                key={idx}
                className={`flex items-center gap-3 px-3 py-2 rounded-xl text-xs transition-colors ${
                  stepActive
                    ? 'bg-blue-50/80 text-blue-900 font-semibold border border-blue-100'
                    : stepDone
                    ? 'text-slate-700 font-medium'
                    : 'text-slate-400 font-normal'
                }`}
              >
                {stepDone ? (
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                ) : stepActive ? (
                  <Loader2 className="w-4 h-4 text-blue-600 animate-spin shrink-0" />
                ) : (
                  <Circle className="w-4 h-4 text-slate-300 shrink-0" />
                )}
                <span className="truncate">{stepText}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
