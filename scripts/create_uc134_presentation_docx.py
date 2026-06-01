from __future__ import annotations

import html
import re
import struct
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE_MD = ROOT / "results" / "uc134_professional_graph_pack" / "PRESENTATION_EXPLANATIONS_SELECTED_IMAGES.md"
OUTPUT_DOCX = ROOT / "results" / "uc134_professional_graph_pack" / "UC134_Presentation_Explanations_With_Images.docx"

EMU_PER_INCH = 914_400
MAX_IMAGE_WIDTH_EMU = int(6.4 * EMU_PER_INCH)


def xml_escape(value: str) -> str:
    return html.escape(value, quote=True)


def png_size(path: Path) -> tuple[int, int]:
    with path.open("rb") as f:
        header = f.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a PNG: {path}")
    width, height = struct.unpack(">II", header[16:24])
    return width, height


def image_extents(path: Path) -> tuple[int, int]:
    width_px, height_px = png_size(path)
    # Word usually treats images as 96 DPI when no explicit DPI is supplied.
    width_emu = int(width_px / 96 * EMU_PER_INCH)
    height_emu = int(height_px / 96 * EMU_PER_INCH)
    if width_emu > MAX_IMAGE_WIDTH_EMU:
        scale = MAX_IMAGE_WIDTH_EMU / width_emu
        width_emu = MAX_IMAGE_WIDTH_EMU
        height_emu = int(height_emu * scale)
    return width_emu, height_emu


def run_text(text: str, *, bold: bool = False, color: str | None = None, size_half_points: int = 22) -> str:
    props = [f"<w:sz w:val=\"{size_half_points}\"/>"]
    if bold:
        props.insert(0, "<w:b/>")
    if color:
        props.append(f"<w:color w:val=\"{color}\"/>")
    return (
        "<w:r>"
        f"<w:rPr>{''.join(props)}</w:rPr>"
        f"<w:t xml:space=\"preserve\">{xml_escape(text)}</w:t>"
        "</w:r>"
    )


def paragraph(text: str = "", *, style: str | None = None, bold: bool = False, color: str | None = None, size: int = 22) -> str:
    ppr = ""
    if style:
        ppr = f"<w:pPr><w:pStyle w:val=\"{style}\"/></w:pPr>"
    return f"<w:p>{ppr}{run_text(text, bold=bold, color=color, size_half_points=size)}</w:p>"


def bullet(text: str) -> str:
    return (
        "<w:p>"
        "<w:pPr><w:ind w:left=\"720\" w:hanging=\"360\"/></w:pPr>"
        f"{run_text('• ', size_half_points=22)}{run_text(text, size_half_points=22)}"
        "</w:p>"
    )


def page_break() -> str:
    return "<w:p><w:r><w:br w:type=\"page\"/></w:r></w:p>"


def image_paragraph(rid: str, filename: str, cx: int, cy: int) -> str:
    name = xml_escape(filename)
    return f"""
<w:p>
  <w:pPr><w:jc w:val="center"/></w:pPr>
  <w:r>
    <w:drawing>
      <wp:inline distT="0" distB="0" distL="0" distR="0">
        <wp:extent cx="{cx}" cy="{cy}"/>
        <wp:effectExtent l="0" t="0" r="0" b="0"/>
        <wp:docPr id="{rid[3:]}" name="{name}"/>
        <wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>
        <a:graphic>
          <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
            <pic:pic>
              <pic:nvPicPr>
                <pic:cNvPr id="0" name="{name}"/>
                <pic:cNvPicPr/>
              </pic:nvPicPr>
              <pic:blipFill>
                <a:blip r:embed="{rid}"/>
                <a:stretch><a:fillRect/></a:stretch>
              </pic:blipFill>
              <pic:spPr>
                <a:xfrm>
                  <a:off x="0" y="0"/>
                  <a:ext cx="{cx}" cy="{cy}"/>
                </a:xfrm>
                <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
              </pic:spPr>
            </pic:pic>
          </a:graphicData>
        </a:graphic>
      </wp:inline>
    </w:drawing>
  </w:r>
</w:p>
"""


def relationship_xml(image_names: list[str]) -> str:
    rels = [
        '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    ]
    for i, name in enumerate(image_names, start=1):
        rels.append(
            f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{xml_escape(name)}"/>'
        )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(rels)
        + "</Relationships>"
    )


def content_types(image_names: list[str]) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="png" ContentType="image/png"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        "</Types>"
    )


def styles_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:styleId="Title">
    <w:name w:val="Title"/>
    <w:rPr><w:b/><w:color w:val="17212B"/><w:sz w:val="36"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:rPr><w:b/><w:color w:val="17212B"/><w:sz w:val="32"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:rPr><w:b/><w:color w:val="17212B"/><w:sz w:val="28"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/>
    <w:rPr><w:b/><w:color w:val="334155"/><w:sz w:val="24"/></w:rPr>
  </w:style>
</w:styles>
"""


def document_xml(body_xml: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document
  xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
  xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
  xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
  xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
  xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
  <w:body>
    {body_xml}
    <w:sectPr>
      <w:pgSz w:w="12240" w:h="15840"/>
      <w:pgMar w:top="720" w:right="720" w:bottom="720" w:left="720" w:header="720" w:footer="720" w:gutter="0"/>
    </w:sectPr>
  </w:body>
</w:document>
"""


def parse_markdown() -> tuple[str, list[Path], list[str]]:
    source_dir = SOURCE_MD.parent
    image_paths: list[Path] = []
    image_names: list[str] = []
    image_rids: dict[str, str] = {}
    body: list[str] = []

    for raw_line in SOURCE_MD.read_text().splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line == "---":
            body.append(paragraph(""))
            continue
        if line.startswith("# "):
            body.append(paragraph(line[2:], style="Title"))
            continue
        if line.startswith("## "):
            if body:
                body.append(page_break())
            body.append(paragraph(line[3:], style="Heading1"))
            continue
        if line.startswith("### "):
            body.append(paragraph(line[4:], style="Heading2"))
            continue
        if line.startswith("- "):
            body.append(bullet(line[2:]))
            continue
        image_match = re.fullmatch(r"!\[(.*?)\]\((.*?)\)", line)
        if image_match:
            alt, rel_path = image_match.groups()
            image_path = (source_dir / rel_path).resolve()
            if image_path.exists():
                if image_path.name not in image_rids:
                    image_names.append(image_path.name)
                    image_paths.append(image_path)
                    image_rids[image_path.name] = f"rId{len(image_names)}"
                rid = image_rids[image_path.name]
                cx, cy = image_extents(image_path)
                body.append(image_paragraph(rid, image_path.name, cx, cy))
                body.append(paragraph(alt, color="64748B", size=18))
            else:
                body.append(paragraph(f"[Missing image: {rel_path}]", color="C2255C"))
            continue

        # Remove simple Markdown bold markers but keep the words.
        line = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
        body.append(paragraph(line))

    return "\n".join(body), image_paths, image_names


def build_docx() -> None:
    body, image_paths, image_names = parse_markdown()
    OUTPUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUTPUT_DOCX, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types(image_names))
        z.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            "</Relationships>",
        )
        z.writestr("word/document.xml", document_xml(body))
        z.writestr("word/styles.xml", styles_xml())
        z.writestr("word/_rels/document.xml.rels", relationship_xml(image_names))
        for image_path in image_paths:
            z.write(image_path, f"word/media/{image_path.name}")
    print(OUTPUT_DOCX)


if __name__ == "__main__":
    build_docx()
