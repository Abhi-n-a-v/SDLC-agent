import json
import logging
import re
from typing import Any, Dict, List, Optional

from backend.core.llm_service import LLMService
from backend.core.prompt_validation import require_valid_software_project_idea
from backend.schemas.clarification_schema import AISuggestion, ClarificationQuestion, PromptAnalysis
from backend.schemas.requirement_schema import RequirementDocument
from backend.schemas.usecase_schema import UseCaseDocument
from backend.services.diagram_builder import ensure_use_case_diagrams

logger = logging.getLogger("sdlc_agent.agents.requirement")


class RequirementAgent:
    """
    Analyzes informal project ideas and produces structured requirements documents (SRS).
    Supports instant, intelligent upfront prompt analysis and specification clarification.
    """

    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm = llm_service or LLMService()

    def analyze_for_clarification(
        self, project_idea: str, constraints: Optional[Dict[str, Any]] = None
    ) -> PromptAnalysis:
        """
        Analyzes the user's software idea and immediately formulates critical specification questions
        (features wanted, tech stack, scale, deployment, timeline) tailored specifically to the project domain.
        """
        require_valid_software_project_idea(project_idea)
        idea_lower = project_idea.lower()

        # Domain Detection
        if any(w in idea_lower for w in ["crm", "customer relationship", "lead", "sales pipeline"]):
            return self._build_crm_analysis(project_idea, constraints)
        elif any(w in idea_lower for w in ["ecommerce", "e-commerce", "shop", "store", "cart"]):
            return self._build_ecommerce_analysis(project_idea, constraints)
        elif any(w in idea_lower for w in ["hospital", "clinic", "health", "patient", "doctor", "telehealth"]):
            return self._build_healthcare_analysis(project_idea, constraints)
        elif any(w in idea_lower for w in ["inventory", "warehouse", "stock", "supply chain"]):
            return self._build_inventory_analysis(project_idea, constraints)
        elif any(w in idea_lower for w in ["chat", "messaging", "social", "community", "forum"]):
            return self._build_chat_analysis(project_idea, constraints)
        elif any(w in idea_lower for w in ["task", "project management", "kanban", "jira", "todo"]):
            return self._build_pm_analysis(project_idea, constraints)
        else:
            return self._build_general_analysis(project_idea, constraints)

    def _build_crm_analysis(self, idea: str, constraints: Optional[Dict[str, Any]] = None) -> PromptAnalysis:
        return PromptAnalysis(
            domain="Customer Relationship Management (CRM)",
            project_summary=f"A modern CRM system designed to streamline contact management, sales pipelines, and customer interactions: '{idea}'.",
            clarification_questions=[
                ClarificationQuestion(
                    id="Q1",
                    question="What core CRM capabilities and functional modules do you want to build?",
                    category="functional",
                    recommended_answer="Lead Capture, Sales Pipeline (Kanban), Contact Management & Activity Log",
                    options=[
                        "Lead Capture, Sales Pipeline (Kanban), Contact Management & Activity Log",
                        "Customer Support Helpdesk, Ticketing & SLA Tracking",
                        "Email Marketing Automation & Campaign Analytics",
                        "Full-Suite: Sales Pipeline + Customer Support + Email Sync",
                    ],
                ),
                ClarificationQuestion(
                    id="Q2",
                    question="Which technology stack do you prefer for this CRM application?",
                    category="architecture",
                    recommended_answer="React + FastAPI (Python) + PostgreSQL",
                    options=[
                        "React + FastAPI (Python) + PostgreSQL",
                        "Next.js + Node.js (Prisma) + PostgreSQL",
                        "Python Django + SQLite (Lightweight / Local)",
                        "Vue.js + FastAPI + SQLite (Offline-First)",
                    ],
                ),
                ClarificationQuestion(
                    id="Q3",
                    question="Who are the primary target users and expected team scale?",
                    category="scale",
                    recommended_answer="Small to Mid-Sized Sales Team (5–25 users, Role-Based Access)",
                    options=[
                        "Solo Founder / Micro Business (1–3 users)",
                        "Small to Mid-Sized Sales Team (5–25 users, Role-Based Access)",
                        "Large Enterprise Multi-Tenant (100+ sales reps with audit trails)",
                    ],
                ),
                ClarificationQuestion(
                    id="Q4",
                    question="What are your deployment and data sovereignty requirements?",
                    category="deployment",
                    recommended_answer="Self-Hosted Docker Container (Local / Private Cloud)",
                    options=[
                        "Self-Hosted Docker Container (Local / Private Cloud)",
                        "Local Offline Desktop App (SQLite)",
                        "Public Cloud SaaS (AWS / GCP / Azure)",
                    ],
                ),
                ClarificationQuestion(
                    id="Q5",
                    question="What is your target budget and delivery timeline?",
                    category="timeline",
                    recommended_answer="Agile MVP in 4–6 weeks",
                    options=[
                        "Rapid Prototype in 2 weeks",
                        "Agile MVP in 4–6 weeks",
                        "Production Release in 3 months",
                    ],
                ),
            ],
            suggestions=[
                AISuggestion(
                    id="S1",
                    title="Add a Caching Layer (Redis)",
                    description="Cache active pipeline stages and customer directory for sub-50ms lookups.",
                    icon="trend",
                    category="Performance",
                ),
                AISuggestion(
                    id="S2",
                    title="Role-Based Access Control (RBAC)",
                    description="Ensure sales reps only see their assigned leads while managers access company-wide metrics.",
                    icon="shield",
                    category="Security",
                ),
                AISuggestion(
                    id="S3",
                    title="Use Containerization (Docker)",
                    description="Standardize deployment across local development, staging, and private cloud servers.",
                    icon="layers",
                    category="DevOps",
                ),
            ],
            assumptions=[
                "System requires authentication with Sales Rep and Sales Manager roles.",
                "Primary interface is web-responsive dashboard with real-time pipeline status.",
            ],
            detected_constraints=[
                "High data reliability for deal tracking and customer records.",
                "Offline-capable or local self-hosted deployment option.",
            ],
        )

    def _build_ecommerce_analysis(self, idea: str, constraints: Optional[Dict[str, Any]] = None) -> PromptAnalysis:
        return PromptAnalysis(
            domain="E-Commerce & Digital Retail",
            project_summary=f"An e-commerce platform for catalog browsing, cart checkout, and order fulfillment: '{idea}'.",
            clarification_questions=[
                ClarificationQuestion(
                    id="Q1",
                    question="What product catalog and checkout capabilities are needed?",
                    category="functional",
                    recommended_answer="Product Catalog with Variants, Cart, Checkout & Stripe Payment",
                    options=[
                        "Product Catalog with Variants, Cart, Checkout & Stripe Payment",
                        "Multi-Vendor Marketplace with Vendor Storefronts",
                        "B2B Wholesale with Bulk Pricing & Invoicing",
                    ],
                ),
                ClarificationQuestion(
                    id="Q2",
                    question="Which technology stack do you prefer?",
                    category="architecture",
                    recommended_answer="React + FastAPI + PostgreSQL",
                    options=[
                        "React + FastAPI + PostgreSQL",
                        "Next.js + Node.js + Stripe + PostgreSQL",
                        "Python Django + SQLite",
                    ],
                ),
                ClarificationQuestion(
                    id="Q3",
                    question="How should inventory and order fulfillment be managed?",
                    category="functional",
                    recommended_answer="Automated stock reduction upon paid order with email notifications",
                    options=[
                        "Automated stock reduction upon paid order with email notifications",
                        "Integration with external 3PL warehouse API",
                        "Manual admin order status updates",
                    ],
                ),
                ClarificationQuestion(
                    id="Q4",
                    question="Target delivery timeline?",
                    category="timeline",
                    recommended_answer="MVP in 4–8 weeks",
                    options=["Rapid MVP in 3 weeks", "MVP in 4–8 weeks", "Full Storefront in 3 months"],
                ),
            ],
            suggestions=[
                AISuggestion(
                    id="S1",
                    title="Catalog Search Optimization",
                    description="Implement full-text indexing for instant product filtering by brand and price.",
                    icon="speed",
                ),
                AISuggestion(
                    id="S2",
                    title="Idempotent Payment Processing",
                    description="Prevent double-charging using webhook signatures and transaction lockouts.",
                    icon="lock",
                ),
                AISuggestion(
                    id="S3",
                    title="Containerized Micro-Architecture",
                    description="Decouple product catalog from order processing via Docker containers.",
                    icon="layers",
                ),
            ],
            assumptions=["Customers require guest and registered user checkout flows."],
            detected_constraints=["PCI-DSS compliance via tokenized gateway payments."],
        )

    def _build_healthcare_analysis(self, idea: str, constraints: Optional[Dict[str, Any]] = None) -> PromptAnalysis:
        return PromptAnalysis(
            domain="Healthcare & Medical Management",
            project_summary=f"A healthcare management system for patient records, appointment scheduling, and clinical workflows: '{idea}'.",
            clarification_questions=[
                ClarificationQuestion(
                    id="Q1",
                    question="What core clinical workflows do you want to support?",
                    category="functional",
                    recommended_answer="Patient Registration, Doctor Appointment Scheduling & Medical Records (EHR)",
                    options=[
                        "Patient Registration, Doctor Appointment Scheduling & Medical Records (EHR)",
                        "Telehealth Video Consultations & Digital Prescriptions",
                        "Hospital Inpatient Bed Tracking, Pharmacy & Billing",
                    ],
                ),
                ClarificationQuestion(
                    id="Q2",
                    question="Which technology stack do you prefer for this medical system?",
                    category="architecture",
                    recommended_answer="React + FastAPI (Python) + PostgreSQL (Encrypted at rest)",
                    options=[
                        "React + FastAPI (Python) + PostgreSQL (Encrypted at rest)",
                        "Next.js + Node.js + PostgreSQL",
                        "Local Offline Desktop (Python / SQLite)",
                    ],
                ),
                ClarificationQuestion(
                    id="Q3",
                    question="What data privacy & compliance standards apply?",
                    category="security",
                    recommended_answer="HIPAA / GDPR compliance with encrypted patient data and audit logs",
                    options=[
                        "HIPAA / GDPR compliance with encrypted patient data and audit logs",
                        "Internal clinic private network (no external internet exposure)",
                        "Standard role-based data security",
                    ],
                ),
            ],
            suggestions=[
                AISuggestion(
                    id="S1",
                    title="End-to-End Field-Level Encryption",
                    description="Encrypt PHI (Protected Health Information) fields at rest and during transit.",
                    icon="lock",
                ),
                AISuggestion(
                    id="S2",
                    title="Immutable Audit Logging",
                    description="Record tamper-proof timestamps for every medical record view or modification.",
                    icon="shield",
                ),
                AISuggestion(
                    id="S3",
                    title="Automated Appointment Reminders",
                    description="Reduce no-shows with scheduled SMS/Email appointment alerts.",
                    icon="trend",
                ),
            ],
            assumptions=["Doctors, nurses, and receptionists have strict role-segregated dashboards."],
            detected_constraints=["Regulatory compliance for medical data retention."],
        )

    def _build_inventory_analysis(self, idea: str, constraints: Optional[Dict[str, Any]] = None) -> PromptAnalysis:
        return PromptAnalysis(
            domain="Inventory & Supply Chain Management",
            project_summary=f"An inventory control system for stock tracking, barcode scanning, and order reorders: '{idea}'.",
            clarification_questions=[
                ClarificationQuestion(
                    id="Q1",
                    question="What inventory features and hardware integrations are needed?",
                    category="functional",
                    recommended_answer="Stock In/Out Tracking, Barcode/QR Scanning & Low-Stock Alerts",
                    options=[
                        "Stock In/Out Tracking, Barcode/QR Scanning & Low-Stock Alerts",
                        "Multi-Warehouse Inventory with Transfer Orders",
                        "Purchase Order Management & Supplier Directory",
                    ],
                ),
                ClarificationQuestion(
                    id="Q2",
                    question="Which technology stack do you prefer?",
                    category="architecture",
                    recommended_answer="React + FastAPI + SQLite / PostgreSQL",
                    options=[
                        "React + FastAPI + SQLite / PostgreSQL",
                        "Local Desktop App (Python / SQLite)",
                        "Next.js + Node.js + PostgreSQL",
                    ],
                ),
                ClarificationQuestion(
                    id="Q3",
                    question="Is offline operation required in the warehouse?",
                    category="deployment",
                    recommended_answer="Yes, local offline-capable system with periodic sync",
                    options=[
                        "Yes, local offline-capable system with periodic sync",
                        "No, connected LAN or cloud is always available",
                    ],
                ),
            ],
            suggestions=[
                AISuggestion(
                    id="S1",
                    title="Barcode / QR Scanning Integration",
                    description="Enable camera-based mobile and hardware USB laser barcode scanning.",
                    icon="speed",
                ),
                AISuggestion(
                    id="S2",
                    title="Automated Reorder Triggers",
                    description="Notify purchasing managers when stock falls below minimum safety thresholds.",
                    icon="trend",
                ),
                AISuggestion(
                    id="S3",
                    title="Optimistic Offline Locking",
                    description="Prevent conflicting stock updates when multiple warehouse staff scan simultaneously.",
                    icon="shield",
                ),
            ],
            assumptions=["Stock items are identified by unique SKU or barcode numbers."],
            detected_constraints=["Fast response time (<200ms) for warehouse barcode scanning."],
        )

    def _build_chat_analysis(self, idea: str, constraints: Optional[Dict[str, Any]] = None) -> PromptAnalysis:
        return PromptAnalysis(
            domain="Real-Time Messaging & Collaboration",
            project_summary=f"A real-time messaging application for communication, channels, and file sharing: '{idea}'.",
            clarification_questions=[
                ClarificationQuestion(
                    id="Q1",
                    question="What communication features are needed?",
                    category="functional",
                    recommended_answer="1-on-1 Direct Messages, Group Channels & File Attachments",
                    options=[
                        "1-on-1 Direct Messages, Group Channels & File Attachments",
                        "Voice/Video WebRTC Calling + Group Channels",
                        "Customer Support Live Chat Widget",
                    ],
                ),
                ClarificationQuestion(
                    id="Q2",
                    question="Preferred real-time technology stack?",
                    category="architecture",
                    recommended_answer="React + FastAPI (WebSockets) + PostgreSQL + Redis PubSub",
                    options=[
                        "React + FastAPI (WebSockets) + PostgreSQL + Redis PubSub",
                        "Next.js + Socket.io + Node.js",
                        "Local LAN Peer-to-Peer",
                    ],
                ),
            ],
            suggestions=[
                AISuggestion(
                    id="S1",
                    title="WebSocket Connection Pooling",
                    description="Manage heartbeat pings and auto-reconnection for reliable mobile sockets.",
                    icon="speed",
                ),
                AISuggestion(
                    id="S2",
                    title="End-to-End Encryption (E2EE)",
                    description="Encrypt message payloads on the client device before transmission.",
                    icon="lock",
                ),
                AISuggestion(
                    id="S3",
                    title="Redis Pub/Sub Message Broker",
                    description="Distribute chat events across multiple backend worker nodes.",
                    icon="layers",
                ),
            ],
            assumptions=["Messages are delivered in real time with unread indicators."],
            detected_constraints=["Low latency socket communication."],
        )

    def _build_pm_analysis(self, idea: str, constraints: Optional[Dict[str, Any]] = None) -> PromptAnalysis:
        return PromptAnalysis(
            domain="Project & Task Management",
            project_summary=f"A project management system for tracking tasks, sprint planning, and team delivery: '{idea}'.",
            clarification_questions=[
                ClarificationQuestion(
                    id="Q1",
                    question="What project management methodologies and views are required?",
                    category="functional",
                    recommended_answer="Kanban Board, Task Lists, Assignees & Due Dates",
                    options=[
                        "Kanban Board, Task Lists, Assignees & Due Dates",
                        "Scrum Sprint Planning, Backlog & Velocity Burndown Charts",
                        "Gantt Charts & Project Milestone Tracking",
                    ],
                ),
                ClarificationQuestion(
                    id="Q2",
                    question="Which technology stack do you prefer?",
                    category="architecture",
                    recommended_answer="React + FastAPI + PostgreSQL",
                    options=[
                        "React + FastAPI + PostgreSQL",
                        "Next.js + Node.js (Prisma)",
                        "Local Desktop App (Python / SQLite)",
                    ],
                ),
            ],
            suggestions=[
                AISuggestion(
                    id="S1",
                    title="Drag-and-Drop Kanban Interaction",
                    description="Provide smooth column drag-and-drop state updates with optimistic UI.",
                    icon="speed",
                ),
                AISuggestion(
                    id="S2",
                    title="Activity Feeds & Notifications",
                    description="Keep team members aligned with instant updates on task assignment and comments.",
                    icon="trend",
                ),
                AISuggestion(
                    id="S3",
                    title="Containerized Local Deployment",
                    description="Deliver frictionless self-hosting using a single docker-compose setup.",
                    icon="layers",
                ),
            ],
            assumptions=["Team members belong to organizations and projects."],
            detected_constraints=["Intuitive, low-friction task creation."],
        )

    def _build_general_analysis(self, idea: str, constraints: Optional[Dict[str, Any]] = None) -> PromptAnalysis:
        return PromptAnalysis(
            domain="Custom Software Application",
            project_summary=f"An engineered software solution tailored to user requirements: '{idea}'.",
            clarification_questions=[
                ClarificationQuestion(
                    id="Q1",
                    question="What are the essential core features and capabilities you want to build?",
                    category="functional",
                    recommended_answer="Core Workflow Engine, User Authentication & Dashboard",
                    options=[
                        "Core Workflow Engine, User Authentication & Dashboard",
                        "CRUD Data Management with Reporting & Exports",
                        "Automated Processing Pipeline with REST APIs",
                    ],
                ),
                ClarificationQuestion(
                    id="Q2",
                    question="Which technology stack do you want to use?",
                    category="architecture",
                    recommended_answer="React (Frontend) + FastAPI (Backend) + SQLite / PostgreSQL",
                    options=[
                        "React (Frontend) + FastAPI (Backend) + SQLite / PostgreSQL",
                        "Next.js + Node.js (Fullstack JavaScript)",
                        "Python Django + SQLite (Batteries-Included)",
                        "Local Desktop / CLI Tool (Python)",
                    ],
                ),
                ClarificationQuestion(
                    id="Q3",
                    question="Who is the target audience and what is the expected scale?",
                    category="scale",
                    recommended_answer="Single Team / Small Business (1–20 concurrent users)",
                    options=[
                        "Single User / Personal Tool",
                        "Single Team / Small Business (1–20 concurrent users)",
                        "Public Web Application (High Concurrency)",
                    ],
                ),
                ClarificationQuestion(
                    id="Q4",
                    question="Where will this system be deployed and hosted?",
                    category="deployment",
                    recommended_answer="Local Offline / Self-Hosted Docker Container",
                    options=[
                        "Local Offline / Self-Hosted Docker Container",
                        "Cloud Virtual Machine (AWS / DigitalOcean / GCP)",
                        "Serverless Cloud Platform",
                    ],
                ),
                ClarificationQuestion(
                    id="Q5",
                    question="What is your target budget and timeline?",
                    category="timeline",
                    recommended_answer="Agile MVP in 4–6 weeks",
                    options=[
                        "Rapid Prototype in 2 weeks",
                        "Agile MVP in 4–6 weeks",
                        "Standard Release in 3 months",
                    ],
                ),
            ],
            suggestions=[
                AISuggestion(
                    id="S1",
                    title="Add a Caching Layer",
                    description="Improve performance for frequently accessed data and queries.",
                    icon="trend",
                    category="Performance",
                ),
                AISuggestion(
                    id="S2",
                    title="Enhance Test Coverage",
                    description="Add integration and edge-case tests for key business logic modules.",
                    icon="shield",
                    category="Quality",
                ),
                AISuggestion(
                    id="S3",
                    title="Use Containerization",
                    description="Consider Docker for reproducible local execution and deployment.",
                    icon="layers",
                    category="DevOps",
                ),
            ],
            assumptions=["Application requires clean separation between presentation and data layer."],
            detected_constraints=["Fast local execution and maintainable modular architecture."],
        )

    def generate_srs(
        self,
        project_idea: str,
        constraints: Optional[Dict[str, Any]] = None,
        clarifications: Optional[Dict[str, str]] = None,
        progress_callback=None,
    ) -> RequirementDocument:
        """
        Converts the project idea, constraints, and user clarification answers
        into a detailed, IEEE-830 Software Requirements Specification (SRS).
        """
        require_valid_software_project_idea(project_idea)
        system_prompt = """You are a Principal Software Requirements Engineer following IEEE 830 / ISO 29148.
Produce a thorough, detailed Software Requirements Specification (SRS) JSON.

STRICT INPUT VALIDATION:
- Only process a clearly described software project idea.
- If the input is empty, a greeting, random or unrelated text, or too vague to identify the software's purpose, do not generate project-specific requirements, suggestions, technology choices, or documents.
- Ask the user what the software should do, who will use it, and which problem it should solve. Do not invent a project, features, users, assumptions, or technical choices to fill gaps.
- Keep any unresolved details as open questions and derive requirements only from the provided idea and user clarifications.

CRITICAL FORMAT RULES:
- `project_overview`, `problem_statement`, `project_scope` MUST be plain text strings (NOT nested objects!).
- `project_objectives`, `assumptions`, `constraints`, `dependencies`, `open_questions`, `acceptance_criteria` MUST be arrays of plain strings.
- Include 6-8 detailed Functional Requirements (FR-001..FR-008) covering: Authentication/RBAC, core domain modules from clarifications, search/filtering, notifications/audit logging, and reporting/analytics. Each FR must have 2-3 specific, testable acceptance criteria.
- Include 4-5 quantitative Non-Functional Requirements (NFR-001..NFR-005) covering Performance (response time ms), Security (encryption/auth), Scalability (concurrent users), Availability (uptime %), and Usability.
- Include 3-4 Stakeholders, 3-4 Actors, and 3-4 Business Rules.
- Exact JSON item shapes:
  stakeholders: [{"name":"...","role":"...","interest":"..."}]
  actors: [{"name":"...","description":"..."}]
  functional_requirements / non_functional_requirements: [{"id":"FR-001","title":"...","description":"Detailed requirement statement.","priority":"Must|Should|Could","acceptance_criteria":["Testable criterion 1","Testable criterion 2"],"source":"user_input|assumption|recommendation","confirmation_required":false}]
  business_rules: [{"id":"BR-001","rule":"..."}]
- Return ONLY valid JSON."""

        user_prompt = (
            f"IDEA: {project_idea}\n"
            f"CONSTRAINTS: {json.dumps(constraints or {}, separators=(',', ':'))}\n"
            f"USER CLARIFICATIONS & TECH CHOICES: {json.dumps(clarifications or {}, separators=(',', ':'))}\n"
            f"Generate the detailed RequirementDocument JSON."
        )

        return self.llm.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema_class=RequirementDocument,
            temperature=0.2,
            max_tokens=1600,
            progress_callback=progress_callback,
        )

    def generate_use_cases(
        self,
        srs: RequirementDocument,
        progress_callback=None,
    ) -> UseCaseDocument:
        """
        Generates detailed Use Case Specifications (UC-001..UC-005) plus UML Use Case,
        Sequence, and Activity Mermaid diagrams derived directly from the SRS.
        """
        system_prompt = """You are a Senior Systems Analyst & UML Modeling Architect.
Based on the SRS, produce a UseCaseDocument JSON containing detailed Use Cases and valid Mermaid diagrams.

CRITICAL FORMAT RULES:
- `overview` MUST be a plain string.
- Include 4-5 detailed Use Cases (UC-001..UC-005) mapped to SRS FR IDs, with `preconditions`, step-by-step `main_flow`, `alternative_flows`, and `postconditions`.
- `mermaid_use_case_diagram`: Valid Mermaid `flowchart LR` showing Actors on left connected to Use Case nodes inside a `subgraph System` boundary. Example: `flowchart LR\\n  Actor1([User]) --> UC1([UC-001: Login])\\n  subgraph System\\n    UC1\\n  end`
- `mermaid_sequence_diagram`: Valid Mermaid `sequenceDiagram` showing a primary end-to-end user workflow across Actor, Frontend, Backend API, and Database.
- `mermaid_activity_diagram`: Valid Mermaid `flowchart TD` showing the main workflow steps and decision branches (`{Valid?}`).
- Do NOT wrap Mermaid strings in ```mermaid fences inside JSON. Use \\n for newlines inside diagram strings.
- Return ONLY valid JSON."""

        fr_list = [{"id": r.id, "title": r.title} for r in srs.functional_requirements]
        actors_list = [a.name for a in srs.actors]
        user_prompt = (
            f"OVERVIEW: {srs.project_overview[:300]}\n"
            f"ACTORS: {json.dumps(actors_list, separators=(',', ':'))}\n"
            f"FRs: {json.dumps(fr_list, separators=(',', ':'))}\n"
            f"Generate the UseCaseDocument JSON with UC-001..UC-005 and all 3 Mermaid diagrams."
        )

        uc_doc = self.llm.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema_class=UseCaseDocument,
            temperature=0.2,
            max_tokens=1300,
            progress_callback=progress_callback,
        )
        return ensure_use_case_diagrams(uc_doc, srs)
