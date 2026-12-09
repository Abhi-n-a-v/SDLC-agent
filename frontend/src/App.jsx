import React, { useState, useEffect, useRef } from 'react';
import Header from './components/Header';
import PromptBar from './components/PromptBar';
import CurrentAgentCard from './components/CurrentAgentCard';
import AISuggestionsCard from './components/AISuggestionsCard';
import BottomStatusBar from './components/BottomStatusBar';
import ClarificationModal from './components/ClarificationModal';
import DocumentWorkspace from './components/DocumentWorkspace';
import SettingsModal from './components/SettingsModal';
import { api } from './services/api';

export default function App() {
  const [llmHealth, setLlmHealth] = useState(null);
  const [currentProject, setCurrentProject] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isRunning, setIsRunning] = useState(false);

  // Agent State (Matching Mockup)
  const [currentAgent, setCurrentAgent] = useState('Design Agent');
  const [agentStatus, setAgentStatus] = useState('idle'); // 'idle', 'running', 'completed', 'failed'
  const [progressPercent, setProgressPercent] = useState(68);
  const [currentStep, setCurrentStep] = useState('Creating system architecture and design artifacts...');

  // Suggestions & Artifacts
  const [suggestions, setSuggestions] = useState([]);
  const [documents, setDocuments] = useState({});
  const [overallProgress, setOverallProgress] = useState(34);
  const [nextStep, setNextStep] = useState('Complete design artifacts and move to development.');
  const [errorMessage, setErrorMessage] = useState(null);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  // Modals
  const [isClarificationOpen, setIsClarificationOpen] = useState(false);
  const [analysisData, setAnalysisData] = useState(null);
  const [isDocsOpen, setIsDocsOpen] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);

  const wsRef = useRef(null);

  // 1. Initial Health Check
  useEffect(() => {
    api.getHealth()
      .then((res) => setLlmHealth(res.llm))
      .catch((err) => console.warn('Health check warning:', err));
  }, []);

  // Live elapsed timer + polling fallback while workflow is running
  useEffect(() => {
    if (!isRunning || !currentProject?.id) return;

    const timer = setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);

    const poller = setInterval(async () => {
      try {
        const proj = await api.getProject(currentProject.id);
        await refreshDocuments(currentProject.id);
        if (proj.status === 'completed') {
          setIsRunning(false);
          setAgentStatus('completed');
          setProgressPercent(100);
          setOverallProgress(100);
          setNextStep('All engineering documents ready for review and export.');
        } else if (proj.status === 'failed') {
          setIsRunning(false);
          setAgentStatus('failed');
        }
      } catch (e) {
        // Ignore transient poll errors
      }
    }, 3000);

    return () => {
      clearInterval(timer);
      clearInterval(poller);
    };
  }, [isRunning, currentProject?.id]);

  // 2. Setup WebSocket for live agent progress
  useEffect(() => {
    if (!currentProject?.id) return;

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/projects/${currentProject.id}`;
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'agent_progress') {
          setCurrentAgent(data.agent_name);
          setAgentStatus(data.status);
          setProgressPercent(data.progress_percent);
          setCurrentStep(data.current_step);

          if (data.status === 'completed') {
            refreshDocuments(currentProject.id);
          }

          // Update overall progress roughly based on agent stages
          if (data.agent_name.includes('Requirement')) {
            setOverallProgress(Math.round(data.progress_percent * 0.25));
            setNextStep('Synthesize requirements and prepare execution plan.');
          } else if (data.agent_name.includes('Planning')) {
            setOverallProgress(25 + Math.round(data.progress_percent * 0.25));
            setNextStep('Finalize Work Breakdown Structure and design system.');
          } else if (data.agent_name.includes('Design')) {
            setOverallProgress(50 + Math.round(data.progress_percent * 0.25));
            setNextStep('Complete design artifacts and move to manager audit.');
          } else if (data.agent_name.includes('Manager')) {
            setOverallProgress(75 + Math.round(data.progress_percent * 0.25));
            setNextStep('Review validation report and approve engineering dossier.');
          }
        } else if (data.type === 'workflow_completed') {
          setIsRunning(false);
          setAgentStatus('completed');
          setProgressPercent(100);
          setOverallProgress(100);
          setNextStep('All engineering documents ready for review and export.');
          refreshDocuments(currentProject.id);
        } else if (data.type === 'workflow_failed') {
          setIsRunning(false);
          setAgentStatus('failed');
          setErrorMessage(data.error || 'Workflow failed.');
        }
      } catch (e) {
        console.error('WS parse error:', e);
      }
    };

    return () => {
      ws.close();
    };
  }, [currentProject?.id]);

  const refreshDocuments = async (projectId) => {
    try {
      const docs = await api.getDocuments(projectId);
      setDocuments(docs);
    } catch (e) {
      console.warn('Documents not yet ready:', e);
    }
  };

  // 3. User submits idea -> Step 1: Prompt Analysis & Clarification
  const handleGenerate = async (formData) => {
    setErrorMessage(null);
    try {
      setIsAnalyzing(true);

      // Create or update project
      const project = await api.createProject(formData);
      setCurrentProject(project);

      // Run prompt analysis
      setCurrentAgent('Requirement Agent');
      setAgentStatus('running');
      setCurrentStep('Analyzing project idea for domain & clarification questions...');
      setProgressPercent(20);
      const analysis = await api.analyzePrompt(project.id);
      setAnalysisData(analysis);
      if (analysis.suggestions?.length) {
        setSuggestions(analysis.suggestions);
      }

      setIsAnalyzing(false);
      setAgentStatus('idle');
      setProgressPercent(100);

      // Open Clarification Modal so user can answer/review
      setIsClarificationOpen(true);
    } catch (err) {
      setIsAnalyzing(false);
      setAgentStatus('idle');
      setErrorMessage(err.message || 'Unable to analyze this project idea.');
    }
  };

  // 4. User confirms clarifications -> Step 2: Full Multi-Agent Workflow
  const handleProceedWorkflow = async (userAnswers) => {
    if (!currentProject) return;

    try {
      setErrorMessage(null);
      setElapsedSeconds(0);
      setIsClarificationOpen(false);
      setIsRunning(true);
      setCurrentAgent('Requirement Agent');
      setAgentStatus('running');
      setProgressPercent(15);
      setCurrentStep('Synthesizing requirements and generating SRS...');
      setOverallProgress(15);

      await api.executeWorkflow(currentProject.id, userAnswers);
    } catch (err) {
      setIsRunning(false);
      setAgentStatus('failed');
      setErrorMessage(`Workflow execution error: ${err.message}`);
    }
  };

  // Load a previous project
  const handleSelectProject = async (projectId) => {
    try {
      const proj = await api.getProject(projectId);
      setCurrentProject(proj);
      refreshDocuments(projectId);

      const clarif = await api.getClarifications(projectId);
      if (clarif?.analysis) {
        setAnalysisData(clarif.analysis);
        if (clarif.analysis.suggestions?.length) {
          setSuggestions(clarif.analysis.suggestions);
        }
      }

      if (proj.status === 'completed') {
        setCurrentAgent('Manager Agent');
        setAgentStatus('completed');
        setProgressPercent(100);
        setOverallProgress(100);
        setNextStep('Project dossier completed. Click View Docs to inspect and export.');
      }
    } catch (err) {
      alert(`Load project error: ${err.message}`);
    }
  };

  const handleNewProject = () => {
    setCurrentProject(null);
    setAnalysisData(null);
    setDocuments({});
    setCurrentAgent('Design Agent');
    setAgentStatus('idle');
    setProgressPercent(68);
    setOverallProgress(34);
    setSuggestions([]);
  };

  const generatedArtifactKeys = Object.keys(documents);
  const artifactsDisplayList =
    generatedArtifactKeys.length > 0
      ? generatedArtifactKeys.map((k) => `${k.toUpperCase()} (MD)`)
      : ['Requirements (MD)', 'Analysis Report (MD)'];

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-slate-800 flex flex-col justify-between p-4 md:p-8 font-sans">
      <div className="max-w-6xl w-full mx-auto space-y-6">
        {/* 1. Header */}
        <Header
          onOpenSettings={() => setIsSettingsOpen(true)}
          llmHealth={llmHealth}
        />

        {/* 2. Search / Prompt Input Bar */}
        <PromptBar
          onGenerate={handleGenerate}
          onValidationError={setErrorMessage}
          isAnalyzing={isAnalyzing}
          isRunning={isRunning}
        />

        {errorMessage && (
          <div role="alert" className="bg-rose-50 border border-rose-200 text-rose-800 px-4 py-3 rounded-xl text-xs flex items-center justify-between">
            <span><strong>Error:</strong> {errorMessage}</span>
            <button onClick={() => setErrorMessage(null)} className="text-rose-600 font-bold ml-4">Dismiss</button>
          </div>
        )}

        {/* 3. Main Workspace Grid: Current Agent (Left) | AI Suggestions (Right) */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
          <div className="lg:col-span-7">
            <CurrentAgentCard
              currentAgent={currentAgent}
              agentStatus={agentStatus}
              progressPercent={progressPercent}
              currentStep={currentStep}
            />
          </div>
          <div className="lg:col-span-5">
            <AISuggestionsCard suggestions={suggestions} />
          </div>
        </div>

        {/* 4. Bottom Status Card */}
        <BottomStatusBar
          overallProgress={overallProgress}
          generatedArtifacts={artifactsDisplayList}
          nextStep={nextStep}
          onOpenDocuments={() => setIsDocsOpen(true)}
        />
      </div>

      {/* Footer subtle brand mark */}
      <footer className="text-center py-4 text-2xs text-slate-400 font-medium">
        Offline-Capable Multi-Agent System • Powered by Local Ollama ({llmHealth?.target_model || 'No model selected'})
        {isRunning && ` • Elapsed: ${elapsedSeconds}s`}
      </footer>

      {/* Clarification Dialog */}
      <ClarificationModal
        isOpen={isClarificationOpen}
        analysis={analysisData}
        onProceed={handleProceedWorkflow}
        onCancel={() => setIsClarificationOpen(false)}
        isExecuting={isRunning}
      />

      {/* Document Workspace Modal */}
      <DocumentWorkspace
        isOpen={isDocsOpen}
        onClose={() => setIsDocsOpen(false)}
        projectId={currentProject?.id}
        projectName={currentProject?.name || 'Software Project'}
        documents={documents}
        onDocumentUpdated={() => currentProject && refreshDocuments(currentProject.id)}
      />

      {/* Settings & Project History Modal */}
      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        onSelectProject={handleSelectProject}
        onNewProject={handleNewProject}
        llmHealth={llmHealth}
        onModelStatusChange={setLlmHealth}
      />
    </div>
  );
}
