# AI-Based SDLC Assistant — Local Offline Multi-Agent System

An offline-capable, production-grade multi-agent AI system that automates the early stages of the Software Development Life Cycle (SDLC). The system transforms informal software project ideas into structured, professional engineering documents through four specialized, collaborating AI agents powered by a model selected from the models already installed in local **Ollama**.

---

## 1. System Architecture & Multi-Agent Flow

```
                      ┌──────────────────────────────────────────────┐
                      │            React + Vite Frontend             │
                      │  Dashboard | Clarification | Docs | Export   │
                      └──────────────────────┬───────────────────────┘
                                             │ REST / WebSockets
                      ┌──────────────────────▼───────────────────────┐
                      │          FastAPI Application Server          │
                      │    Routes, WebSocket Manager, Persistence    │
                      └──────────────────────┬───────────────────────┘
                                             │
             ┌───────────────────────────────┴───────────────────────────────┐
             │                                                               │
   ┌─────────▼──────────┐                                         ┌──────────▼──────────┐
   │  SQLite Database   │                                         │    Manager Agent    │
   │ Projects, History, │                                         │ (Central QA Auditor)│
   │ Documents, Logs    │                                         └──────────┬──────────┘
   └────────────────────┘                                                    │
                                         ┌───────────────────────────────────┼───────────────────────────────────┐
                                         │                                   │                                   │
                               ┌─────────▼─────────┐               ┌─────────▼─────────┐               ┌─────────▼─────────┐
                               │ Requirement Agent │               │  Planning Agent   │               │   Design Agent    │
                               │  (Clarify & SRS)  │               │   (WBS & Risks)   │               │  (HLD, LLD, DB)   │
                               └─────────┬─────────┘               └─────────┬─────────┘               └─────────┬─────────┘
                                         │                                   │                                   │
                                         └───────────────────────────────────┼───────────────────────────────────┘
                                                                             │
                                                              ┌──────────────▼─────────────┐
                                                              │     Shared LLM Service     │
                                                              │ Local Ollama (selected model)│
                                                              │ JSON Sanitization & Retry  │
                                                              └────────────────────────────┘
```

### The Four Specialized Agents

1. **Requirement Agent**
   - **Step 1 (Clarification & Analysis):** Before execution, parses the user's raw prompt to identify the domain, detects missing constraints, generates clarification questions with recommended answers, and formulates proactive AI Suggestions.
   - **Step 2 (SRS Synthesis):** Generates an IEEE 830 / ISO 29148 compliant Software Requirements Specification (SRS) with unique IDs (`FR-001`, `NFR-001`), testable acceptance criteria, priority classifications (`Must`, `Should`, `Could`), business rules, actors, assumptions, and open questions.
2. **Planning Agent**
   - Transforms the approved SRS into a Work Breakdown Structure (WBS).
   - Generates tasks and subtasks with sequential IDs (`TASK-001`), explicit duration estimates, dependency mapping, and suggested responsibilities.
   - Enforces strict traceability back to requirements (`related_requirement_ids`).
   - Builds milestones, schedule timelines, team resource allocations, and a comprehensive risk matrix with mitigation strategies.
3. **Design Agent**
   - **High-Level Design (HLD):** System architecture patterns, component responsibilities, communications, data flows, and external integrations.
   - **Low-Level Design (LLD):** Module breakdown and complete REST API endpoint contracts (Method, Path, Request/Response payloads, status codes).
   - **Database Design:** Relational schema with entities, attributes, primary/foreign keys, and constraint definitions.
   - **Technology Stack:** Frontend, backend, database, and infrastructure recommendations with engineering justifications.
   - **Architecture Diagrams:** Valid Mermaid syntax for system architecture and entity-relationship models (`erDiagram`).
4. **Manager Agent**
   - Serves as the central quality assurance and consistency auditing layer.
   - Cross-checks requirement coverage across tasks and technical designs.
   - Identifies orphaned tasks, unmapped entities, conflicting constraints, or unsupported assumptions.
   - Calculates an overall validation score (0–100) and produces the final Manager Validation Report without silently modifying other agents' outputs.

---

## 2. Technology Stack

- **Backend:** Python 3.10+, FastAPI, Uvicorn, Pydantic v2, SQLite (`sqlite3`)
- **Document Export:** `python-docx` for Word exports, `reportlab` for publication-quality PDF exports
- **Inference & LLM:** Local Ollama (`http://localhost:11434`), runtime-selected installed model
- **Frontend:** React 19, Vite, Tailwind CSS, Lucide React (100% offline-first: zero external CDN scripts or Google fonts)
- **Communication:** REST API + WebSockets for real-time streaming of agent execution status

---

## 3. Offline-First Setup & Installation

### Prerequisites

1. **Python 3.10+**
2. **Node.js 18+ and npm**
3. **Ollama** installed on your machine ([ollama.com](https://ollama.com))

### Step 1: Start Ollama Desktop

Start the Ollama Desktop application. The assistant lists models that are already installed; select one in **Settings → Local LLM Engine**. The assistant does not download, pull, or install models. To check your locally installed models outside the assistant, run:
```bash
ollama list
```

### Step 2: Backend Setup

Activate the virtual environment and install backend dependencies:
```bash
# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt

# Linux / macOS
source venv/bin/activate
pip install -r backend/requirements.txt
```

Verify your environment configuration in `backend/.env` (or copy from `.env.example`):
```ini
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=
LLM_TIMEOUT_SECONDS=240
LLM_MAX_RETRIES=2
DATABASE_PATH=storage/sdlc_agent.db
```
`OLLAMA_MODEL` is optional. The selected installed model is saved locally in SQLite and restored on startup.

### Step 3: Frontend Setup

Install dependencies and build the production bundle:
```bash
cd frontend
npm install
npm run build
cd ..
```

---

## 4. Running the Application

### Option A: Unified Full-Stack Server (Recommended for Offline Use)
The FastAPI backend serves both the API and the bundled React frontend on port `8000`:
```bash
# From the project root
$env:PYTHONPATH="."
python backend/main.py
```
Open your browser to: **`http://localhost:8000/`**

### Option B: Development Mode (with Hot Reloading)
**Terminal 1 — Backend:**
```bash
$env:PYTHONPATH="."
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 — Frontend:**
```bash
cd frontend
npm run dev
```
Open your browser to: **`http://localhost:5173/`**

---

## 5. User Workflow & Features

1. **Enter Idea:** Enter your raw software concept into the top prompt bar. Optional constraints (budget, timeline, team size, preferred stack) can be expanded via the options toggle.
2. **Upfront Clarification Analysis:** When you click **Generate**, the system analyzes your idea first, presents the detected domain and project summary, and displays an interactive clarification questionnaire with recommended answers.
3. **Multi-Agent Execution:** Click **Confirm & Execute Multi-Agent System**. The dashboard updates in real time:
   - **Current Agent Card:** Displays the active agent (Requirement, Planning, Design, Manager), live progress bar, and step-by-step checklist matching the production mockup.
   - **AI Suggestions Card:** Displays proactive architecture suggestions (Caching, Test Coverage, Containerization, etc.).
   - **Bottom Status Bar:** Shows circular completion progress, list of generated artifacts, and the current next step.
4. **Document Workspace & In-Browser Editing:** Click **View Docs** to open the document workspace. Switch between tabs for **SRS**, **Project Plan**, **Technical Design**, and **Manager Audit**. Toggle **Edit** to adjust markdown text directly and save changes.
5. **Professional Document Export:** One-click downloads for:
   - Individual documents as **PDF** or Word **DOCX**
   - Complete combined **SDLC Engineering Dossier** as a unified PDF or DOCX
   - Mermaid diagrams rendered with the same frontend renderer before export and embedded as images in the Use Case specifications and dossier. Diagram rendering failures are shown instead of silently omitting diagrams.
6. **Ollama Model Selection:** Open Settings to list installed models, view their tags and model details, test the Ollama connection, and switch models without restarting. The selection is persisted locally; models are never downloaded by the assistant.
7. **Project History:** Access previous projects via the Settings gear icon, reload their documents, continue working, or delete old sessions. All data persists locally in `storage/sdlc_agent.db`.

---

## 6. Running Automated Tests

Run the backend test suite:
```bash
$env:PYTHONPATH="."
python -m pytest backend/tests -v
```
The document export regression tests verify that all three Use Case diagrams are embedded in individual and complete PDF/DOCX exports.

Validate the training dataset schema:
```bash
python backend/training/scripts/validate_dataset.py
```

---

## 7. Future Model Fine-Tuning & Model Replacement

The architecture strictly decouples agent business logic from model-specific inference via the shared `LLMService` in `backend/core/llm_service.py`. Select any model already installed in Ollama from the Settings page; the choice is persisted in local SQLite and shared by all four agents. No agent code or schemas need to be modified, and the assistant never pulls or installs a model.
- Training data placeholders and validation utilities are located under `backend/training/` to assist in logging and preparing supervised fine-tuning pairs (`task`, `input`, `output`).

---

## 8. Offline Runtime Verification

- **Zero Cloud LLMs:** All inference routes exclusively to `http://localhost:11434`.
- **Zero CDN Requests:** All fonts use system font stacks; all CSS and JavaScript bundles are built and served locally.
- **Local Persistence:** Uses local SQLite file persistence in `storage/sdlc_agent.db`.
- **Local File Generation:** DOCX and PDF files are generated locally via `python-docx` and `ReportLab` into `backend/exports/`.
#\venv\Scripts\python.exe' -m uvicorn backend.main:app --host 127.0.0.1 --port 8000