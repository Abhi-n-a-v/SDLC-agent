import React, { useState } from 'react';
import {
  FileText,
  Download,
  Edit3,
  Save,
  Check,
  X,
  ShieldCheck,
  Compass,
  Code2,
  GitBranch,
} from 'lucide-react';
import { api } from '../services/api';
import MarkdownRenderer from './MarkdownRenderer';
import { renderDocumentDiagrams, renderDossierDiagrams } from '../services/diagramExport';

const DOC_TABS = [
  { id: 'srs', label: 'SRS Specification', icon: FileText },
  { id: 'use_cases', label: 'Use Cases & Diagrams', icon: GitBranch },
  { id: 'plan', label: 'Project Plan', icon: Compass },
  { id: 'design', label: 'Technical Design', icon: Code2 },
  { id: 'manager_report', label: 'Manager Audit', icon: ShieldCheck },
];

export default function DocumentWorkspace({
  isOpen,
  onClose,
  projectId,
  projectName,
  documents,
  onDocumentUpdated,
}) {
  const [activeTab, setActiveTab] = useState('srs');
  const [isEditing, setIsEditing] = useState(false);
  const [editedText, setEditedText] = useState('');
  const [isSaving, setIsSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [isExporting, setIsExporting] = useState(false);

  if (!isOpen) return null;

  const activeDoc = documents?.[activeTab];
  const markdownContent = isEditing
    ? editedText
    : activeDoc?.markdown || `# No content generated yet for ${activeTab.toUpperCase()}.\n\nRun the agents to generate this engineering document.`;

  const handleStartEdit = () => {
    setEditedText(activeDoc?.markdown || '');
    setIsEditing(true);
    setSaveSuccess(false);
  };

  const handleSaveEdit = async () => {
    setIsSaving(true);
    try {
      await api.updateDocument(projectId, activeTab, editedText);
      setIsEditing(false);
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
      if (onDocumentUpdated) onDocumentUpdated();
    } catch (err) {
      alert(`Save error: ${err.message}`);
    } finally {
      setIsSaving(false);
    }
  };

  const downloadBlob = (blob, filename) => {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const handleDownload = async (format) => {
    setIsExporting(true);
    try {
      const diagrams = await renderDocumentDiagrams([activeDoc?.markdown || '']);
      const blob = await api.exportDocument(projectId, activeTab, format, diagrams);
      downloadBlob(blob, `${projectName}_${activeTab}.${format}`);
    } catch (err) {
      alert(`Export error: ${err.message}`);
    } finally {
      setIsExporting(false);
    }
  };

  const handleDownloadAll = async (format) => {
    setIsExporting(true);
    try {
      const diagrams = await renderDossierDiagrams(documents);
      const blob = await api.exportAllDocuments(projectId, format, diagrams);
      downloadBlob(blob, `${projectName}_COMPLETE_SDLC_DOSSIER.${format}`);
    } catch (err) {
      alert(`Dossier export error: ${err.message}`);
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-3 sm:p-6 animate-in fade-in duration-200">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200/90 w-full max-w-5xl h-[92vh] flex flex-col overflow-hidden">
        {/* Top Header */}
        <div className="p-4 px-6 border-b border-slate-200 flex items-center justify-between bg-slate-50/70">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-blue-600 flex items-center justify-center text-white shadow-2xs">
              <FileText className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Engineering Documents Workspace
              </h2>
              <p className="text-xs text-slate-500 font-medium">
                Project: <span className="font-semibold text-slate-700">{projectName}</span>
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Export Actions */}
            <div className="flex items-center bg-white rounded-xl border border-slate-200 p-0.5 shadow-2xs">
              <button
                onClick={() => handleDownload('pdf')}
                disabled={!activeDoc || isExporting}
                className="px-2.5 py-1.5 rounded-lg text-xs font-semibold text-slate-700 hover:text-blue-600 hover:bg-slate-50 transition-colors flex items-center gap-1.5 disabled:opacity-40"
                title="Download this document as PDF"
              >
                <Download className="w-3.5 h-3.5" />
                <span>PDF</span>
              </button>
              <div className="w-px h-4 bg-slate-200 my-auto" />
              <button
                onClick={() => handleDownload('docx')}
                disabled={!activeDoc || isExporting}
                className="px-2.5 py-1.5 rounded-lg text-xs font-semibold text-slate-700 hover:text-blue-600 hover:bg-slate-50 transition-colors flex items-center gap-1.5 disabled:opacity-40"
                title="Download this document as Word DOCX"
              >
                <Download className="w-3.5 h-3.5" />
                <span>DOCX</span>
              </button>
            </div>

            <button
              onClick={() => handleDownloadAll('pdf')}
              disabled={!documents || Object.keys(documents).length === 0 || isExporting}
              className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-900 text-white text-xs font-semibold flex items-center gap-1.5 shadow-2xs disabled:opacity-40"
              title="Download all documents merged into a single PDF dossier"
            >
              <Download className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Dossier PDF</span>
            </button>

            <button
              onClick={() => handleDownloadAll('docx')}
              disabled={!documents || Object.keys(documents).length === 0 || isExporting}
              className="px-3 py-1.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold flex items-center gap-1.5 shadow-2xs disabled:opacity-40"
              title="Download all documents merged into a single Word DOCX dossier"
            >
              <Download className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Dossier DOCX</span>
            </button>

            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors ml-1"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex items-center gap-1 px-6 border-b border-slate-100 bg-white overflow-x-auto">
          {DOC_TABS.map((tab) => {
            const Icon = tab.icon;
            const isSelected = activeTab === tab.id;
            const hasDoc = Boolean(documents?.[tab.id]);

            return (
              <button
                key={tab.id}
                onClick={() => {
                  setActiveTab(tab.id);
                  setIsEditing(false);
                }}
                className={`py-3 px-4 text-xs font-bold flex items-center gap-2 border-b-2 transition-all whitespace-nowrap ${
                  isSelected
                    ? 'border-blue-600 text-blue-600 bg-blue-50/30'
                    : 'border-transparent text-slate-500 hover:text-slate-800'
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{tab.label}</span>
                {hasDoc && (
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" title="Ready" />
                )}
              </button>
            );
          })}

          <div className="ml-auto flex items-center gap-2 py-2">
            {isEditing ? (
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setIsEditing(false)}
                  className="px-3 py-1 text-xs text-slate-500 hover:text-slate-700"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSaveEdit}
                  disabled={isSaving}
                  className="px-3 py-1 rounded-lg bg-emerald-600 text-white text-xs font-semibold flex items-center gap-1 hover:bg-emerald-700 shadow-2xs"
                >
                  <Save className="w-3.5 h-3.5" />
                  <span>{isSaving ? 'Saving...' : 'Save'}</span>
                </button>
              </div>
            ) : (
              <button
                onClick={handleStartEdit}
                disabled={!activeDoc}
                className="px-3 py-1 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-50 text-xs font-medium flex items-center gap-1.5 shadow-2xs disabled:opacity-40"
              >
                <Edit3 className="w-3.5 h-3.5" />
                <span>Edit</span>
              </button>
            )}

            {saveSuccess && (
              <span className="text-xs font-semibold text-emerald-600 flex items-center gap-1">
                <Check className="w-3.5 h-3.5" /> Saved
              </span>
            )}
          </div>
        </div>

        {/* Content Body */}
        <div className="flex-1 overflow-y-auto p-6 md:p-8 bg-slate-50/30">
          {isEditing ? (
            <textarea
              value={editedText}
              onChange={(e) => setEditedText(e.target.value)}
              className="w-full h-full p-4 font-mono text-xs bg-white border border-slate-200 rounded-xl outline-none focus:border-blue-500 leading-relaxed resize-none shadow-2xs text-slate-800"
            />
          ) : (
            <div className="max-w-4xl mx-auto bg-white rounded-xl border border-slate-200/90 shadow-2xs p-6 md:p-10">
              <MarkdownRenderer content={markdownContent} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
