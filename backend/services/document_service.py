import base64
import html
import io
import re
import struct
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
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    Image as PDFImage,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from backend.core.config import EXPORTS_DIR


USE_CASE_DIAGRAM_TITLES = (
    "UML Use Case Diagram",
    "Primary Workflow Sequence Diagram",
    "Core Process Activity Diagram",
)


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
        page_width, page_height = self._pagesize
        self.drawRightString(page_width - 54, 36, text)
        self.drawString(54, 36, "AI SDLC Assistant — Confidential Engineering Document")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(54, 48, page_width - 54, 48)

        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(54, page_height - 36, "AI-Based SDLC Specification")
            self.line(54, page_height - 42, page_width - 54, page_height - 42)

        self.restoreState()


class DocumentExportService:
    @staticmethod
    def _normalize_diagram_title(title: str) -> str:
        return re.sub(r"^\d+(?:\.\d+)*\.\s*", "", title.strip())

    @classmethod
    def _prepare_diagram_export(
        cls,
        markdown_text: str,
        diagram_images: Optional[List[Dict[str, str]]],
        require_use_case_diagrams: bool = False,
    ) -> tuple[str, List[bytes], List[tuple[str, str]]]:
        lines = markdown_text.splitlines()
        output_lines = []
        diagram_blocks = []
        current_title = ""
        index = 0

        while index < len(lines):
            line = lines[index]
            heading = re.match(r"^\s*#{1,6}\s+(.+?)\s*$", line)
            if heading:
                current_title = cls._normalize_diagram_title(heading.group(1))

            if line.strip().startswith("```"):
                language = line.strip()[3:].strip().lower()
                if language == "mermaid":
                    source_lines = []
                    index += 1
                    while index < len(lines) and not lines[index].strip().startswith("```"):
                        source_lines.append(lines[index])
                        index += 1
                    source = (
                        "\n".join(source_lines)
                        .replace("\\r\\n", "\n")
                        .replace("\\n", "\n")
                        .replace("\r\n", "\n")
                        .replace("\r", "\n")
                        .strip()
                    )
                    diagram_blocks.append((current_title, source))
                    output_lines.append(f"__SDLC_DIAGRAM_{len(diagram_blocks) - 1}__")
                else:
                    output_lines.append(line)
                index += 1
                continue

            output_lines.append(line)
            index += 1

        expected = set(USE_CASE_DIAGRAM_TITLES)
        actual_titles = [title for title, _ in diagram_blocks]
        if require_use_case_diagrams:
            missing = expected.difference(actual_titles)
            if missing:
                raise ValueError(
                    "Cannot export Use Case Specifications: missing Mermaid diagrams: "
                    + ", ".join(title for title in USE_CASE_DIAGRAM_TITLES if title in missing)
                )

        images = diagram_images or []
        if len(images) != len(diagram_blocks):
            raise ValueError(
                f"Diagram rendering is incomplete: expected {len(diagram_blocks)} rendered image(s), "
                f"received {len(images)}."
            )

        image_bytes = []
        for diagram_index, ((title, source), image) in enumerate(zip(diagram_blocks, images)):
            if image.get("title") != title:
                raise ValueError(
                    f"Diagram {diagram_index + 1} title mismatch: expected '{title}', "
                    f"received '{image.get('title', '')}'."
                )
            rendered_source = str(image.get("source", "")).replace("\\n", "\n").strip()
            if rendered_source != source:
                raise ValueError(f'The rendered source for "{title}" does not match the document.')

            image_data = str(image.get("image_data", ""))
            prefix = "data:image/png;base64,"
            if not image_data.startswith(prefix) or len(image_data) > 16 * 1024 * 1024:
                raise ValueError(f'The rendered image for "{title}" is missing or too large.')
            try:
                decoded = base64.b64decode(image_data[len(prefix):], validate=True)
            except (ValueError, base64.binascii.Error) as exc:
                raise ValueError(f'The rendered image for "{title}" is not valid base64.') from exc
            width, height = cls._png_dimensions(decoded, title)
            if width * height > 40_000_000:
                raise ValueError(f'The rendered image for "{title}" exceeds the supported dimensions.')
            image_bytes.append(decoded)

        return "\n".join(output_lines), image_bytes, diagram_blocks

    @staticmethod
    def _png_dimensions(image_data: bytes, title: str) -> tuple[int, int]:
        if len(image_data) < 24 or image_data[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f'The rendered image for "{title}" is not a valid PNG.')
        width, height = struct.unpack(">II", image_data[16:24])
        if not width or not height:
            raise ValueError(f'The rendered image for "{title}" is blank.')
        return width, height

    @classmethod
    def contains_mermaid(cls, markdown_text: str) -> bool:
        return bool(re.search(r"(?im)^\s*```mermaid\s*$", markdown_text))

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
        diagram_images: Optional[List[Dict[str, str]]] = None,
        require_use_case_diagrams: bool = False,
    ) -> Path:
        """Generates a professionally formatted Word (.docx) document."""
        markdown_text, rendered_images, diagram_blocks = cls._prepare_diagram_export(
            markdown_text, diagram_images, require_use_case_diagrams
        )
        doc = docx.Document()
        image_index = 0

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
                h2.paragraph_format.keep_with_next = True
                r = h2.add_run(line_str[3:])
                r.font.name = "Calibri"
                r.font.size = Pt(16)
                r.font.bold = True
                r.font.color.rgb = RGBColor(37, 99, 235)  # Blue-600
                h2.paragraph_format.space_before = Pt(16)
                h2.paragraph_format.space_after = Pt(6)
            elif line_str.startswith("### "):
                h3 = doc.add_paragraph()
                h3.paragraph_format.keep_with_next = True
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
            elif re.fullmatch(r"__SDLC_DIAGRAM_\d+__", line_str):
                title, _ = diagram_blocks[image_index]
                width, height = cls._png_dimensions(rendered_images[image_index], title)
                aspect_ratio = width / height
                max_width = 6.5
                max_height = 8.8
                image_width = min(max_width, max_height * aspect_ratio)
                image_height = image_width / aspect_ratio
                paragraph = doc.add_paragraph()
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                paragraph.paragraph_format.keep_together = True
                paragraph.add_run().add_picture(
                    io.BytesIO(rendered_images[image_index]),
                    width=Inches(image_width),
                    height=Inches(image_height),
                )
                paragraph.paragraph_format.space_after = Pt(8)
                image_index += 1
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
        diagram_images: Optional[List[Dict[str, str]]] = None,
        require_use_case_diagrams: bool = False,
    ) -> Path:
        """Generates a publication-quality PDF document using ReportLab Platypus."""
        markdown_text, rendered_images, diagram_blocks = cls._prepare_diagram_export(
            markdown_text, diagram_images, require_use_case_diagrams
        )
        image_dimensions = [
            cls._png_dimensions(image_data, diagram_blocks[index][0])
            for index, image_data in enumerate(rendered_images)
        ]
        page_size = (
            landscape(letter)
            if any(width / height > 1.3 for width, height in image_dimensions)
            else letter
        )
        image_index = 0
        fname = output_filename or f"{cls._sanitize_filename(project_name)}_{cls._sanitize_filename(doc_title)}.pdf"
        out_path = EXPORTS_DIR / fname

        doc = SimpleDocTemplate(
            str(out_path),
            pagesize=page_size,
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
            elif re.fullmatch(r"__SDLC_DIAGRAM_\d+__", line_str):
                width, height = image_dimensions[image_index]
                aspect_ratio = width / height
                max_width = doc.width
                max_height = doc.height - 44
                image_width = min(max_width, max_height * aspect_ratio)
                image_height = image_width / aspect_ratio
                diagram_flowables = [
                    PDFImage(
                        io.BytesIO(rendered_images[image_index]),
                        width=image_width,
                        height=image_height,
                        hAlign="CENTER",
                    ),
                    Spacer(1, 8),
                ]
                if story and isinstance(story[-1], Paragraph) and story[-1].style.name in (
                    "CustomH2",
                    "CustomH3",
                ):
                    diagram_flowables.insert(0, story.pop())
                story.append(
                    KeepTogether(diagram_flowables)
                )
                image_index += 1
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
        text = html.escape(text, quote=False)
        t = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
        t = re.sub(r"`(.*?)`", r'<font color="#1D4ED8" name="Courier"><b>\1</b></font>', t)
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
    def export_all_docx(
        cls,
        project_name: str,
        documents: Dict[str, Any],
        diagram_images: Optional[List[Dict[str, str]]] = None,
    ) -> Path:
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
            diagram_images=diagram_images,
            require_use_case_diagrams=bool(documents.get("use_cases", {}).get("markdown")),
        )

    @classmethod
    def export_all_pdf(
        cls,
        project_name: str,
        documents: Dict[str, Any],
        diagram_images: Optional[List[Dict[str, str]]] = None,
    ) -> Path:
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
            diagram_images=diagram_images,
            require_use_case_diagrams=bool(documents.get("use_cases", {}).get("markdown")),
        )
