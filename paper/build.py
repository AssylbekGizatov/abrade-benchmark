"""Build the paper: sections/*.md -> paper.md -> paper.docx -> paper.pdf, and refresh the README.

    python paper/build.py [--no-pdf]

Numbers are filled in by abrade.report from results/main. Citations are set by pandoc from
references.json with the style in apa.csl: replace that file to switch to another style.
"""

from __future__ import annotations

import argparse
import functools
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pypandoc
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Twips
from docx.text.paragraph import Paragraph
from matplotlib.font_manager import FontProperties, findfont
from PIL import ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from abrade import report  # noqa: E402
from abrade.config import HOME  # noqa: E402

OUT = HOME / "paper"
TITLE = "A Benchmark for Novelty Loss and Machine Abduction in Human\u2013LLM Co-Authored Research Writing"
AUTHOR = "Assylbek Gizatov"
ORCID = "https://orcid.org/0009-0009-2557-0767"
AFFILIATION = [
    "Independent Researcher, Atyrau, Kazakhstan",
    "B.Sc. in Mathematical and Computational Science, Astana IT University",
]
FONT = "Times New Roman"
MARK = re.compile(r"(<!-- results:start -->\n).*?(\n<!-- results:end -->)", re.S)


# --- text --------------------------------------------------------------------
def compose(f: dict) -> str:
    block = [
        f'::: {{custom-style="Title"}}\n{TITLE}\n:::',
        f'::: {{custom-style="Author"}}\n{AUTHOR} [![ORCID iD](orcid.png){{height=0.38cm}}]({ORCID})\n:::',
        '::: {custom-style="Affiliation"}\n' + "\\\n".join([*AFFILIATION, f"<{ORCID}>"]) + "\n:::",
    ]
    parts = [report.fill(p.read_text(encoding="utf-8"), f).strip() for p in sorted((HERE / "sections").glob("*.md"))]
    return "\n\n".join(block + parts) + "\n"


def refresh_readme(f: dict) -> None:
    path = ROOT / "README.md"
    template = (HERE / "readme_results.md").read_text(encoding="utf-8").strip()
    text = path.read_text(encoding="utf-8")
    new = MARK.sub(lambda m: m[1] + report.fill(template, f) + m[2], text)
    path.write_text(new, encoding="utf-8", newline="\n")


# --- Word --------------------------------------------------------------------
def pandoc(*args: str) -> str:
    done = subprocess.run([pypandoc.get_pandoc_path(), *args], capture_output=True, text=True, encoding="utf-8", cwd=OUT)
    if done.returncode or "WARNING" in done.stderr:
        raise RuntimeError(f"pandoc: {done.stderr.strip()}")
    return done.stdout


def set_font(style, size: float | None = None, bold: bool | None = None, italic: bool | None = None, name: str = FONT) -> None:
    style.font.name = name
    fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
    for key in list(fonts.attrib):
        if key.endswith("Theme"):
            del fonts.attrib[key]
    for key in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(key), name)
    style.font.color.rgb = RGBColor(0, 0, 0)
    if size:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic


def set_paragraph(style, before=0.0, after=0.0, line=1.0, align=None, keep_next=None, first=None, left=None) -> None:
    p = style.paragraph_format
    p.space_before, p.space_after = Pt(before), Pt(after)
    p.line_spacing_rule, p.line_spacing = WD_LINE_SPACING.MULTIPLE, line
    if align is not None:
        p.alignment = align
    if keep_next is not None:
        p.keep_with_next = keep_next
    if first is not None:
        p.first_line_indent = Cm(first)
    if left is not None:
        p.left_indent = Cm(left)


def reference_doc(path: Path) -> None:
    """Pandoc's own reference document in the look of the manuscript."""
    with open(path, "wb") as fh:
        subprocess.run([pypandoc.get_pandoc_path(), "--print-default-data-file", "reference.docx"], stdout=fh, check=True)
    doc = Document(str(path))
    styles = doc.styles
    justify, centre, left = WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT
    styles.add_style("Affiliation", 1).base_style = styles["Normal"]
    for name, size, before, after, align in (
        ("Normal", 12, 0, 6, None),
        ("Body Text", 12, 0, 6, justify),
        ("First Paragraph", 12, 0, 6, justify),
        ("Compact", 12, 0, 2, justify),
        ("Affiliation", 12, 0, 12, centre),
        ("Bibliography", 10.5, 0, 4, left),
        ("Image Caption", 10, 2, 12, left),
        ("Table Caption", 10, 10, 4, left),
        ("Captioned Figure", 12, 10, 0, centre),
    ):
        set_font(styles[name], size, italic=False)
        set_paragraph(styles[name], before, after, 1.12 if size == 12 else 1.0, align)
    styles["Table Caption"].paragraph_format.keep_with_next = True
    styles["Captioned Figure"].paragraph_format.keep_with_next = True
    set_paragraph(styles["Bibliography"], 0, 4, 1.0, left, first=-1.0, left=1.0)
    set_font(styles["Title"], 16, bold=True)
    set_paragraph(styles["Title"], 0, 14, 1.05, centre, True)
    set_font(styles["Author"], 13, bold=True)
    set_paragraph(styles["Author"], 0, 4, 1.0, centre, True)
    for level, size, before, after, italic in ((1, 14, 18, 6, False), (2, 12, 12, 4, False), (3, 12, 8, 3, True)):
        style = styles[f"Heading {level}"]
        set_font(style, size, bold=True, italic=italic)
        set_paragraph(style, before, after, 1.0, left, True)
    section = doc.sections[0]
    section.page_width, section.page_height = Cm(21.0), Cm(29.7)
    section.left_margin = section.right_margin = Cm(2.5)
    section.top_margin, section.bottom_margin = Cm(2.3), Cm(2.3)
    section.header_distance, section.footer_distance, section.gutter = Cm(1.2), Cm(1.2), Cm(0)
    doc.save(str(path))


def border(cell, **edges) -> None:
    pr = cell._tc.get_or_add_tcPr()
    box = pr.find(qn("w:tcBorders"))
    if box is None:
        box = OxmlElement("w:tcBorders")
        pr.append(box)
    for edge in ("top", "bottom"):
        if edge in edges:
            tag = OxmlElement(f"w:{edge}")
            for key, value in (("val", "single"), ("sz", str(edges[edge])), ("space", "0"), ("color", "000000")):
                tag.set(qn(f"w:{key}"), value)
            box.append(tag)


# Column widths are measured with the font of the table, because neither pandoc nor LibreOffice does it.
TABLE_SIZE, TEXT_WIDTH, PADDING = 9, 453.5, 11.0  # points


@functools.cache
def _font(bold: bool) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(findfont(FontProperties(family=FONT, weight="bold" if bold else "normal")), 1000)


def text_width(text: str, bold: bool) -> float:
    return _font(bold).getlength(text) * TABLE_SIZE / 1000


def lines_needed(words: list[float], width: float, space: float) -> int:
    lines, used = 1, 0.0
    for w in words:
        if used and used + space + w > width:
            lines, used = lines + 1, 0.0
        used += (space if used else 0.0) + w
    return lines


def column_widths(table) -> list[float]:
    """Between the longest word and the longest line of every column; headings may take three lines."""
    least, best = [0.0] * len(table.columns), [0.0] * len(table.columns)
    for i, row in enumerate(table.rows):
        for j, cell in enumerate(row.cells):
            bold = i == 0 or any(run.font.bold for p in cell.paragraphs for run in p.runs)
            words = [text_width(w, bold) for w in cell.text.split(" ") if w]
            if not words:
                continue
            width, space = max(words), text_width(" ", bold)
            least[j] = max(least[j], width)
            while lines_needed(words, width + 0.5, space) > (3 if i == 0 else 1):
                width += 1
            best[j] = max(best[j], width)
    least, best = [w + PADDING for w in least], [w + PADDING for w in best]
    room, wish = TEXT_WIDTH - sum(least), sum(best) - sum(least)
    if room >= wish:
        extra = min(12.0, (room - wish) / len(best))
        return [w + extra for w in best]
    return [a + (b - a) * max(room, 0) / wish for a, b in zip(least, best, strict=True)]


def set_widths(table) -> None:
    widths = [round(20 * w) for w in column_widths(table)]  # twentieths of a point
    table.autofit = False
    total = table._tbl.tblPr.find(qn("w:tblW"))
    total.set(qn("w:w"), str(sum(widths)))
    total.set(qn("w:type"), "dxa")
    for node, width in zip(table._tbl.tblGrid.findall(qn("w:gridCol")), widths, strict=True):
        node.set(qn("w:w"), str(width))
    for row in table.rows:
        for cell, width in zip(row.cells, widths, strict=True):
            cell.width = Twips(width)


def space_after_blocks(doc) -> None:
    """Word has no space after a table or a list, so the next paragraph gets it."""
    body = list(doc.element.body)
    for previous, node in zip(body, body[1:], strict=False):
        if node.tag != qn("w:p"):
            continue
        p = Paragraph(node, doc)
        listed = previous.tag == qn("w:p") and previous.find(f".//{qn('w:numPr')}") is not None
        if previous.tag == qn("w:tbl") and not p.style.name.startswith("Heading"):
            p.paragraph_format.space_before = Pt(12)
        elif listed and node.find(f".//{qn('w:numPr')}") is None and p.style.name in ("Body Text", "First Paragraph"):
            p.paragraph_format.space_before = Pt(6)


def style_tables(doc) -> None:
    for table in doc.tables:
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_widths(table)
        rows = table.rows
        for i, row in enumerate(rows):
            pr = row._tr.get_or_add_trPr()
            pr.append(OxmlElement("w:cantSplit"))
            for cell in row.cells:
                border(cell, **({"top": 8, "bottom": 4} if i == 0 else {"bottom": 8} if i == len(rows) - 1 else {}))
                for p in cell.paragraphs:
                    p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(2), Pt(2)
                    p.paragraph_format.line_spacing = 1.0
                    p.paragraph_format.keep_with_next = i < len(rows) - 1 and len(rows) < 25
                    if p.alignment in (None, WD_ALIGN_PARAGRAPH.JUSTIFY):
                        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    for run in p.runs:
                        run.font.size = Pt(TABLE_SIZE)
                        run.font.bold = True if i == 0 else run.font.bold


def page_numbers(doc) -> None:
    p = doc.sections[0].footer.paragraphs[0] if doc.sections[0].footer.paragraphs else doc.sections[0].footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for kind, text in (("begin", ""), (None, "PAGE"), ("end", "")):
        run = p.add_run()
        run.font.name, run.font.size = FONT, Pt(10)
        if kind:
            tag = OxmlElement("w:fldChar")
            tag.set(qn("w:fldCharType"), kind)
        else:
            tag = OxmlElement("w:instrText")
            tag.set(qn("xml:space"), "preserve")
            tag.text = text
        run._r.append(tag)


def keep_names_with_prompts(doc) -> None:
    body = list(doc.element.body)
    for node, following in zip(body, body[1:], strict=False):
        if node.tag == following.tag == qn("w:p") and Paragraph(following, doc).style.name == "Source Code":
            Paragraph(node, doc).paragraph_format.keep_with_next = True


def repair_formulas(doc) -> None:
    """Pandoc marks upright words twice; the schema allows one of the two marks."""
    for pr in doc.element.body.iter(qn("m:rPr")):
        style = pr.find(qn("m:sty"))
        if pr.find(qn("m:nor")) is not None and style is not None:
            pr.remove(style)


def link_icon(doc) -> None:
    """Word keeps the link of a picture inside the picture, and LibreOffice reads no other form."""
    for link in doc.element.body.findall(f".//{qn('w:hyperlink')}"):
        inline = link.find(f".//{qn('wp:inline')}")
        if inline is None:
            continue
        for side in "TBLR":
            inline.set(f"dist{side}", "0")
        click = OxmlElement("a:hlinkClick")
        click.set(qn("r:id"), link.get(qn("r:id")))
        inline.find(qn("wp:docPr")).append(click)
        for run in list(link):
            link.addprevious(run)
        link.getparent().remove(link)


def drop_build_paths(doc) -> None:
    """Pandoc stores the full paths of the style and of the references as properties of the document."""
    rels = doc.part.package.rels
    for key in [k for k, r in rels.items() if r.reltype.endswith("/custom-properties")]:
        del rels[key]


def finish(path: Path) -> None:
    doc = Document(str(path))
    drop_build_paths(doc)
    link_icon(doc)
    style_tables(doc)
    space_after_blocks(doc)
    keep_names_with_prompts(doc)
    repair_formulas(doc)
    page_numbers(doc)
    code = next((s for s in doc.styles if s.name == "Source Code"), None)
    if code is not None:
        set_font(code, 8.5, name="Consolas")
        set_paragraph(code, 0, 8, 1.0, WD_ALIGN_PARAGRAPH.LEFT)
        for name in ("Verbatim Char",):
            set_font(doc.styles[name], 8.5, name="Consolas")
    doc.core_properties.title, doc.core_properties.author = TITLE, AUTHOR
    doc.core_properties.comments = ""
    doc.save(str(path))


# --- PDF ---------------------------------------------------------------------
def soffice() -> str:
    places = [
        os.environ.get("SOFFICE", ""),
        shutil.which("soffice") or "",
        str(Path.home() / ".local/opt/libreoffice/program/soffice.exe"),
        r"C:\Program Files\LibreOffice\program\soffice.exe",
    ]
    for place in places:
        if place and Path(place).exists():
            return place
    raise FileNotFoundError("LibreOffice not found; set SOFFICE or use --no-pdf")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--no-pdf", action="store_true")
    args = parser.parse_args()
    f = report.facts("main")
    OUT.mkdir(parents=True, exist_ok=True)
    source, word, base = OUT / "paper.md", OUT / "paper.docx", OUT / "reference.docx"
    source.write_text(compose(f), encoding="utf-8", newline="\n")
    reference_doc(base)
    pandoc(
        "paper.md",
        "--from",
        "markdown+tex_math_dollars",
        "--to",
        "docx",
        "--reference-doc",
        str(base),
        "--citeproc",
        "--csl",
        str(HERE / "apa.csl"),
        "--bibliography",
        str(HERE / "references.json"),
        "--number-sections",
        "--resource-path",
        f"{OUT}{os.pathsep}{HERE}",
        "-o",
        str(word),
    )
    base.unlink()
    finish(word)
    if HOME == ROOT:
        refresh_readme(f)
    if not args.no_pdf:
        subprocess.run(
            [soffice(), "--headless", "--convert-to", "pdf", "--outdir", str(OUT), str(word)], check=True, capture_output=True
        )
    print("done")


if __name__ == "__main__":
    main()
