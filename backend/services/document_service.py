import io
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from backend.core.config import EXPORTS_DIR


class NumberedCanvas(canvas.Canvas):
    """Canvas that performs a two-pass rendering to add 'Page X of Y' footers."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            super().showPage()
        super().save()

    def draw_page_number(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#64748B"))

        # Footer
        text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(letter[0] - 54, 36, text)
        self.drawString(54, 36, "AI SDLC Assistant — Confidential Engineering Document")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(54, 48, letter[0] - 54, 48)

        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(54, letter[1] - 36, "AI-Based SDLC Specification")
            self.line(54, letter[1] - 42, letter[0] - 54, letter[1] - 42)

        self.restoreState()


class DocumentExportService:
    @staticmethod
    def _sanitize_filename(name: str) -> str:
        clean = re.sub(r"[^\w\-_.]", "_", name.strip())
        return clean[:60] or "sdlc_document"

    @classmethod
    def export_docx(
        cls,
        project_name: str,
        doc_title: str,
        markdown_text: str,
        output_filename: Optional[str] = None,
    ) -> Path:
        """Generates a professionally formatted Word (.docx) document."""
        doc = docx.Document()

        # Set standard margins
        sections = doc.sections
        for section in sections:
            section.top_margin = Inches(1)
            section.bottom_margin = Inches(1)
            section.left_margin = Inches(1)
            section.right_margin = Inches(1)

        # Document Header / Title
        title_para = doc.add_paragraph()
        title_run = title_para.add_run(doc_title)
        title_run.font.name = "Calibri"
        title_run.font.size = Pt(24)
        title_run.font.bold = True
        title_run.font.color.rgb = RGBColor(30, 41, 59)  # Slate-800
        title_para.paragraph_format.space_after = Pt(4)

        sub_para = doc.add_paragraph()
        sub_run = sub_para.add_run(f"Project: {project_name} | Generated on {datetime.now().strftime('%B %d, %Y')}")
        sub_run.font.name = "Calibri"
        sub_run.font.size = Pt(11)
        sub_run.font.italic = True
        sub_run.font.color.rgb = RGBColor(100, 116, 139)  # Slate-500
        sub_para.paragraph_format.space_after = Pt(20)

        # Parse markdown lines into Word paragraphs / tables
        lines = markdown_text.split("\n")
        in_table = False
        table_rows: List[List[str]] = []

        for line in lines:
            line_str = line.strip()

            # Table handling
            if line_str.startswith("|") and line_str.endswith("|"):
                # Table row
                cells = [c.strip() for c in line_str.split("|")[1:-1]]
                # Skip separator lines |---|---|
                if any(re.match(r"^:?-+:?$", c) for c in cells):
                    continue
                in_table = True
                table_rows.append(cells)
                continue
            elif in_table:
                # Flush table
                cls._render_docx_table(doc, table_rows)
                in_table = False
                table_rows = []

            if not line_str:
                continue

            if line_str.startswith("# "):
                # Skip main H1 since we added doc_title
                continue
            elif line_str.startswith("## "):
                h2 = doc.add_paragraph()
                r = h2.add_run(line_str[3:])
                r.font.name = "Calibri"
                r.font.size = Pt(16)
                r.font.bold = True
                r.font.color.rgb = RGBColor(37, 99, 235)  # Blue-600
                h2.paragraph_format.space_before = Pt(16)
                h2.paragraph_format.space_after = Pt(6)
            elif line_str.startswith("### "):
                h3 = doc.add_paragraph()
                r = h3.add_run(line_str[4:])
                r.font.name = "Calibri"
                r.font.size = Pt(13)
                r.font.bold = True
                r.font.color.rgb = RGBColor(51, 65, 85)
                h3.paragraph_format.space_before = Pt(12)
                h3.paragraph_format.space_after = Pt(4)
            elif line_str.startswith("- ") or line_str.startswith("* "):
                p = doc.add_paragraph(style="List Bullet")
                cls._add_formatted_text(p, line_str[2:])
                p.paragraph_format.space_after = Pt(3)
            elif line_str.startswith("```"):
                # Code block marker
                continue
            else:
                p = doc.add_paragraph()
                cls._add_formatted_text(p, line_str)
                p.paragraph_format.space_after = Pt(6)

        if in_table and table_rows:
            cls._render_docx_table(doc, table_rows)

        fname = output_filename or f"{cls._sanitize_filename(project_name)}_{cls._sanitize_filename(doc_title)}.docx"
        out_path = EXPORTS_DIR / fname
        doc.save(str(out_path))
        return out_path

    @staticmethod
    def _add_formatted_text(paragraph, text: str):
        # Quick inline bold and code formatting
        parts = re.split(r"(\*\*.*?\*\*|`.*?`)", text)
        for part in parts:
            if part.startswith("**") and part.endswith("**"):
                r = paragraph.add_run(part[2:-2])
                r.font.bold = True
            elif part.startswith("`") and part.endswith("`"):
                r = paragraph.add_run(part[1:-1])
                r.font.name = "Consolas"
                r.font.size = Pt(9.5)
                r.font.color.rgb = RGBColor(29, 78, 216)
            else:
                paragraph.add_run(part)

    @staticmethod
    def _render_docx_table(doc, rows: List[List[str]]):
        if not rows:
            return
        num_cols = max(len(r) for r in rows)
        table = doc.add_table(rows=len(rows), cols=num_cols)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        for row_idx, row_data in enumerate(rows):
            is_header = row_idx == 0
            for col_idx in range(num_cols):
                cell_text = row_data[col_idx] if col_idx < len(row_data) else ""
                cell = table.cell(row_idx, col_idx)
                cell.text = cell_text

                # Formatting
                p = cell.paragraphs[0]
                p.paragraph_format.space_before = Pt(3)
                p.paragraph_format.space_after = Pt(3)
                if is_header:
                    for r in p.runs:
                        r.font.bold = True
                        r.font.size = Pt(10)
                        r.font.color.rgb = RGBColor(15, 23, 42)
                    shading = parse_xml(r'<w:shd {} w:fill="F1F5F9"/>'.format(nsdecls("w")))
                    cell._tc.get_or_add_tcPr().append(shading)
                else:
                    for r in p.runs:
                        r.font.size = Pt(9.5)

        doc.add_paragraph().paragraph_format.space_after = Pt(8)

    @classmethod
    def export_pdf(
        cls,
        project_name: str,
        doc_title: str,
        markdown_text: str,
        output_filename: Optional[str] = None,
    ) -> Path:
        """Generates a publication-quality PDF document using ReportLab Platypus."""
        fname = output_filename or f"{cls._sanitize_filename(project_name)}_{cls._sanitize_filename(doc_title)}.pdf"
        out_path = EXPORTS_DIR / fname

        doc = SimpleDocTemplate(
            str(out_path),
            pagesize=letter,
            leftMargin=54,
            rightMargin=54,
            topMargin=54,
            bottomMargin=54,
        )

        styles = getSampleStyleSheet()
        normal_style = ParagraphStyle(
            "CustomNormal",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#334155"),
            spaceAfter=6,
        )
        title_style = ParagraphStyle(
            "CustomTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#0F172A"),
            spaceAfter=4,
        )
        subtitle_style = ParagraphStyle(
            "CustomSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#64748B"),
            spaceAfter=18,
        )
        h2_style = ParagraphStyle(
            "CustomH2",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#2563EB"),
            spaceBefore=14,
            spaceAfter=6,
            keepWithNext=True,
        )
        h3_style = ParagraphStyle(
            "CustomH3",
            parent=styles["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=15,
            textColor=colors.HexColor("#1E293B"),
            spaceBefore=10,
            spaceAfter=4,
            keepWithNext=True,
        )
        bullet_style = ParagraphStyle(
            "CustomBullet",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=13,
            textColor=colors.HexColor("#334155"),
            leftIndent=15,
            spaceAfter=3,
        )

        story = []

        # Title Block
        story.append(Paragraph(doc_title, title_style))
        story.append(
            Paragraph(
                f"Project: <b>{project_name}</b> | Generated on {datetime.now().strftime('%B %d, %Y')}",
                subtitle_style,
            )
        )
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#E2E8F0"), spaceAfter=14))

        # Parse lines
        lines = markdown_text.split("\n")
        in_table = False
        table_rows = []

        for line in lines:
            line_str = line.strip()

            if line_str.startswith("|") and line_str.endswith("|"):
                cells = [c.strip() for c in line_str.split("|")[1:-1]]
                if any(re.match(r"^:?-+:?$", c) for c in cells):
                    continue
                in_table = True
                table_rows.append(cells)
                continue
            elif in_table:
                # Render table flowable
                t = cls._build_pdf_table(table_rows, normal_style)
                if t:
                    story.append(t)
                    story.append(Spacer(1, 10))
                in_table = False
                table_rows = []

            if not line_str:
                continue

            if line_str.startswith("# "):
                continue
            elif line_str.startswith("## "):
                story.append(Paragraph(cls._clean_md_inline(line_str[3:]), h2_style))
            elif line_str.startswith("### "):
                story.append(Paragraph(cls._clean_md_inline(line_str[4:]), h3_style))
            elif line_str.startswith("- ") or line_str.startswith("* "):
                story.append(Paragraph(f"• {cls._clean_md_inline(line_str[2:])}", bullet_style))
            elif line_str.startswith("```"):
                continue
            else:
                story.append(Paragraph(cls._clean_md_inline(line_str), normal_style))

        if in_table and table_rows:
            t = cls._build_pdf_table(table_rows, normal_style)
            if t:
                story.append(t)

        doc.build(story, canvasmaker=NumberedCanvas)
        return out_path

    @staticmethod
    def _clean_md_inline(text: str) -> str:
        # Convert markdown bold to html tags for ReportLab Paragraph
        t = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
        t = re.sub(r"`(.*?)`", r'<font color="#1D4ED8" name="Courier"><b>\1</b></font>', t)
        t = t.replace("&", "&amp;") if "&amp;" not in t else t
        return t

    @classmethod
    def _build_pdf_table(cls, rows: List[List[str]], style: ParagraphStyle) -> Optional[Table]:
        if not rows:
            return None
        num_cols = max(len(r) for r in rows)
        col_width = (letter[0] - 108) / num_cols

        data = []
        for r_idx, r in enumerate(rows):
            is_hdr = r_idx == 0
            row_cells = []
            for c_idx in range(num_cols):
                val = r[c_idx] if c_idx < len(r) else ""
                clean_val = cls._clean_md_inline(val)
                p_text = f"<b>{clean_val}</b>" if is_hdr else clean_val
                row_cells.append(Paragraph(p_text, style))
            data.append(row_cells)

        t = Table(data, colWidths=[col_width] * num_cols)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                    ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#CBD5E1")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        return t

    @classmethod
    def export_all_docx(cls, project_name: str, documents: Dict[str, Any]) -> Path:
        """Combines all generated documents into one comprehensive DOCX."""
        combined_md = []
        type_names = [
            ("srs", "1. Software Requirements Specification (SRS)"),
            ("use_cases", "2. Use Case Specifications & UML Diagrams"),
            ("plan", "3. Project Execution Plan"),
            ("design", "4. Technical System Design"),
            ("manager_report", "5. Manager Validation Report"),
        ]

        for dtype, dname in type_names:
            if dtype in documents and documents[dtype].get("markdown"):
                combined_md.append(f"\n\n# {dname}\n\n")
                combined_md.append(documents[dtype]["markdown"])

        return cls.export_docx(
            project_name=project_name,
            doc_title=f"{project_name} — Complete SDLC Engineering Dossier",
            markdown_text="\n".join(combined_md),
            output_filename=f"{cls._sanitize_filename(project_name)}_COMPLETE_SDLC_DOSSIER.docx",
        )

    @classmethod
    def export_all_pdf(cls, project_name: str, documents: Dict[str, Any]) -> Path:
        """Combines all generated documents into one comprehensive PDF."""
        combined_md = []
        type_names = [
            ("srs", "1. Software Requirements Specification (SRS)"),
            ("use_cases", "2. Use Case Specifications & UML Diagrams"),
            ("plan", "3. Project Execution Plan"),
            ("design", "4. Technical System Design"),
            ("manager_report", "5. Manager Validation Report"),
        ]

        for dtype, dname in type_names:
            if dtype in documents and documents[dtype].get("markdown"):
                combined_md.append(f"\n\n# {dname}\n\n")
                combined_md.append(documents[dtype]["markdown"])

        return cls.export_pdf(
            project_name=project_name,
            doc_title=f"{project_name} — Complete SDLC Engineering Dossier",
            markdown_text="\n".join(combined_md),
            output_filename=f"{cls._sanitize_filename(project_name)}_COMPLETE_SDLC_DOSSIER.pdf",
        )
