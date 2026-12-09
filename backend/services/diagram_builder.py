import re
from typing import List
from backend.schemas.requirement_schema import RequirementDocument
from backend.schemas.usecase_schema import UseCaseDocument
from backend.schemas.design_schema import DesignDocument


def _safe_id(prefix: str, idx: int) -> str:
    return f"{prefix}{idx}"


def _safe_label(text: str, max_len: int = 42) -> str:
    clean = re.sub(r'["`\[\]\(\)\{\}<>]', " ", str(text or "")).strip()
    clean = re.sub(r"\s+", " ", clean)
    return clean[:max_len] or "Node"


def _is_valid_llm_mermaid(diagram: str) -> bool:
    s = (diagram or "").strip()
    if not s:
        return False
    # Reject repeated identical 'subgraph System' blocks that break Mermaid parsing
    if len(re.findall(r"\bsubgraph\s+System\b", s, flags=re.IGNORECASE)) > 1:
        return False
    return True


def ensure_use_case_diagrams(uc_doc: UseCaseDocument, srs: RequirementDocument) -> UseCaseDocument:
    """Ensures Use Case, Sequence, and Activity Mermaid diagrams are always present and valid."""
    actors = [a.name for a in srs.actors] if srs.actors else [
        a.split(":")[0].strip() for a in uc_doc.actors_summary
    ]
    if not actors:
        actors = ["Primary User", "Administrator"]

    use_cases = uc_doc.use_cases

    # 1. UML Use Case Diagram
    if not _is_valid_llm_mermaid(uc_doc.mermaid_use_case_diagram) and use_cases:
        lines = ["flowchart LR"]
        for i, actor in enumerate(actors[:4], 1):
            aid = _safe_id("ACT", i)
            lines.append(f'  {aid}["{_safe_label(actor, 24)}"]')

        lines.append('  subgraph System["System Boundary"]')
        for j, uc in enumerate(use_cases[:6], 1):
            uid = _safe_id("UC", j)
            lines.append(f'    {uid}(["{_safe_label(uc.id + ": " + uc.title, 36)}"])')
        lines.append("  end")

        for j, uc in enumerate(use_cases[:6], 1):
            uid = _safe_id("UC", j)
            matched_idx = 1
            for i, actor in enumerate(actors[:4], 1):
                if actor.lower() in uc.primary_actor.lower() or uc.primary_actor.lower() in actor.lower():
                    matched_idx = i
                    break
            lines.append(f"  {_safe_id('ACT', matched_idx)} --> {uid}")

        uc_doc.mermaid_use_case_diagram = "\n".join(lines)

    # 2. Sequence Diagram
    if not uc_doc.mermaid_sequence_diagram.strip() and use_cases:
        first_uc = use_cases[0]
        actor_name = _safe_label(first_uc.primary_actor or actors[0], 20)
        lines = [
            "sequenceDiagram",
            f"  actor U as {actor_name}",
            "  participant UI as Frontend UI",
            "  participant API as Backend API",
            "  participant DB as Database",
        ]
        for idx, uc in enumerate(use_cases[:3], 1):
            label = _safe_label(uc.title, 34)
            lines.append(f"  U->>UI: Initiate {label}")
            lines.append(f"  UI->>API: POST /api/{_safe_label(uc.id, 10).lower()}")
            lines.append("  API->>DB: Validate & Persist Record")
            lines.append("  DB-->>API: Success Result")
            lines.append("  API-->>UI: 200 OK Response")
            lines.append(f"  UI-->>U: Display {label} Confirmation")
        uc_doc.mermaid_sequence_diagram = "\n".join(lines)

    # 3. Activity Diagram
    if not uc_doc.mermaid_activity_diagram.strip() and use_cases:
        lines = [
            "flowchart TD",
            '  Start(["Start Session"]) --> Auth["Authenticate & Verify Role"]',
            '  Auth --> Check{"Authorized?"}',
            '  Check -- No --> Denied["Show Access Denied"]',
            '  Denied --> End(["End"])',
        ]
        prev = "Check"
        for idx, uc in enumerate(use_cases[:4], 1):
            nid = _safe_id("Step", idx)
            label = _safe_label(f"{uc.id}: {uc.title}", 34)
            if idx == 1:
                lines.append(f'  Check -- Yes --> {nid}["{label}"]')
            else:
                lines.append(f'  {prev} --> {nid}["{label}"]')
            prev = nid
        lines.append(f'  {prev} --> Audit["Write Audit Log"] --> End')
        uc_doc.mermaid_activity_diagram = "\n".join(lines)

    return uc_doc


def ensure_design_diagrams(design: DesignDocument) -> DesignDocument:
    """Ensures Architecture and ER diagrams are always populated with valid Mermaid syntax."""
    if not design.mermaid_architecture_diagram.strip() and design.major_components:
        lines = ["flowchart TD", '  Client["Web Client / Browser"] --> Gateway["API Layer"]']
        for i, comp in enumerate(design.major_components[:5], 1):
            cid = _safe_id("Comp", i)
            lines.append(f'  Gateway --> {cid}["{_safe_label(comp.name, 30)}"]')
            lines.append(f'  {cid} --> DB[("Primary Database")]')
        design.mermaid_architecture_diagram = "\n".join(lines)

    if not design.mermaid_er_diagram.strip() and design.database_entities:
        lines = ["erDiagram"]
        for ent in design.database_entities[:5]:
            tname = re.sub(r"[^A-Za-z0-9_]", "_", ent.table_name.upper()) or "ENTITY"
            lines.append(f"  {tname} {{")
            for col in ent.columns[:6]:
                cname = re.sub(r"[^A-Za-z0-9_]", "_", col.name) or "col"
                ctype = re.sub(r"[^A-Za-z0-9_]", "", col.data_type) or "string"
                key_tag = " PK" if col.is_primary_key else (" FK" if col.is_foreign_key else "")
                lines.append(f"    {ctype} {cname}{key_tag}")
            lines.append("  }")
        design.mermaid_er_diagram = "\n".join(lines)

    return design
