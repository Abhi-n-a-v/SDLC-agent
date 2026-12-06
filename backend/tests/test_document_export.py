from pathlib import Path
from backend.services.document_service import DocumentExportService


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
