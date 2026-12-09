import base64
import binascii
import struct
import uuid
import zlib
from pathlib import Path
from zipfile import ZipFile

import pytest

from backend.core.config import EXPORTS_DIR
from backend.services.document_service import DocumentExportService


DIAGRAM_SOURCE = [
    ("UML Use Case Diagram", "flowchart LR\n  User --> UC1([Sign In])"),
    ("Primary Workflow Sequence Diagram", "sequenceDiagram\n  User->>API: Sign in\n  API-->>User: Success"),
    ("Core Process Activity Diagram", "flowchart TD\n  Start --> Validate --> Finish"),
]


def _png_data(color):
    def chunk(name, data):
        return (
            struct.pack(">I", len(data))
            + name
            + data
            + struct.pack(">I", binascii.crc32(name + data) & 0xFFFFFFFF)
        )

    width, height = 80, 40
    pixel = bytes(color) + b"\xff"
    row = b"\x00" + pixel * width
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(row * height))
        + chunk(b"IEND", b"")
    )
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")


def _diagram_markdown():
    return "\n\n".join(
        f"## {index}. {title}\n```mermaid\n{source}\n```"
        for index, (title, source) in enumerate(DIAGRAM_SOURCE, 1)
    )


def _rendered_diagrams():
    colors = [(20, 80, 160), (30, 130, 80), (150, 70, 30)]
    return [
        {
            "title": title,
            "source": source,
            "image_data": _png_data(colors[index]),
        }
        for index, (title, source) in enumerate(DIAGRAM_SOURCE)
    ]


def test_export_single_docx_and_pdf(tmp_path):
    md_sample = """# Software Requirements Specification
## 1. Project Overview
This is a test project description.

## 2. Functional Requirements
### FR-001: User Authentication
- **Priority:** `Must`
- **Description:** System shall allow user login.
- **Acceptance Criteria:**
  - [ ] Valid credentials log in
  - [ ] Invalid credentials show error

| Requirement ID | Priority | Description |
|---|---|---|
| FR-001 | Must | User Authentication |
| FR-002 | Should | Book Reservations |
"""
    # Test DOCX export
    docx_path = DocumentExportService.export_docx(
        project_name="UnitTest_Library",
        doc_title="Software Requirements Specification",
        markdown_text=md_sample,
        output_filename="test_srs.docx",
    )
    assert Path(docx_path).exists()
    assert Path(docx_path).stat().st_size > 1000

    # Test PDF export
    pdf_path = DocumentExportService.export_pdf(
        project_name="UnitTest_Library",
        doc_title="Software Requirements Specification",
        markdown_text=md_sample,
        output_filename="test_srs.pdf",
    )
    assert Path(pdf_path).exists()
    assert Path(pdf_path).stat().st_size > 1000


def test_export_all_documents():
    docs = {
        "srs": {"markdown": "## SRS\nRequirements text."},
        "plan": {"markdown": "## Plan\nTimeline text."},
        "design": {"markdown": "## Design\nArchitecture text."},
        "manager_report": {"markdown": "## Manager Report\nValidation score: 95."},
    }

    docx_dossier = DocumentExportService.export_all_docx("UnitTest_Dossier", docs)
    assert Path(docx_dossier).exists()

    pdf_dossier = DocumentExportService.export_all_pdf("UnitTest_Dossier", docs)
    assert Path(pdf_dossier).exists()


def test_export_pdf_handles_special_characters():
    pdf_path = DocumentExportService.export_pdf(
        "Special_Characters",
        "Requirements",
        "## 1. Overview\nUse <Admin> & \"Guest\" accounts.",
        output_filename="special_characters.pdf",
    )
    assert Path(pdf_path).exists()
    assert Path(pdf_path).stat().st_size > 1000


def test_diagrams_are_embedded_in_pdf_docx_and_dossier():
    project_name = f"Diagram_Export_{uuid.uuid4().hex[:8]}"
    output_paths = []
    documents = {
        "srs": {"markdown": "## Requirements\nRequirements are included."},
        "use_cases": {"markdown": _diagram_markdown()},
        "plan": {"markdown": "## Planning\nPlanning is included."},
        "design": {"markdown": "## Design\nDesign is included."},
    }

    try:
        pdf_path = DocumentExportService.export_pdf(
            project_name,
            "Use Case Specifications & UML Diagrams",
            _diagram_markdown(),
            output_filename=f"{project_name}.pdf",
            diagram_images=_rendered_diagrams(),
            require_use_case_diagrams=True,
        )
        output_paths.append(pdf_path)
        docx_path = DocumentExportService.export_docx(
            project_name,
            "Use Case Specifications & UML Diagrams",
            _diagram_markdown(),
            output_filename=f"{project_name}.docx",
            diagram_images=_rendered_diagrams(),
            require_use_case_diagrams=True,
        )
        output_paths.append(docx_path)
        pdf_dossier = DocumentExportService.export_all_pdf(
            project_name, documents, _rendered_diagrams()
        )
        output_paths.append(pdf_dossier)
        docx_dossier = DocumentExportService.export_all_docx(
            project_name, documents, _rendered_diagrams()
        )
        output_paths.append(docx_dossier)

        assert Path(pdf_path).read_bytes().count(b"/Subtype /Image") >= 3
        assert Path(pdf_dossier).read_bytes().count(b"/Subtype /Image") >= 3
        for path in (docx_path, docx_dossier):
            with ZipFile(path) as archive:
                media_files = [name for name in archive.namelist() if name.startswith("word/media/")]
                assert len(media_files) == 3
                document_xml = archive.read("word/document.xml")
                assert b"UML Use Case Diagram" in document_xml
                assert b"Primary Workflow Sequence Diagram" in document_xml
                assert b"Core Process Activity Diagram" in document_xml
                assert b"flowchart LR" not in document_xml
    finally:
        for path in output_paths:
            Path(path).unlink(missing_ok=True)


def test_diagram_export_rejects_missing_or_mismatched_images():
    with pytest.raises(ValueError, match="missing Mermaid diagrams"):
        DocumentExportService.export_pdf(
            "Diagram_Validation",
            "Use Cases",
            "## 1. UML Use Case Diagram\n```mermaid\nflowchart LR\n  User --> Case\n```",
            require_use_case_diagrams=True,
        )

    diagrams = _rendered_diagrams()
    diagrams[0]["source"] = "flowchart LR\n  Unrelated --> Source"
    with pytest.raises(ValueError, match="does not match the document"):
        DocumentExportService.export_docx(
            "Diagram_Validation",
            "Use Cases",
            _diagram_markdown(),
            diagram_images=diagrams,
            require_use_case_diagrams=True,
        )
