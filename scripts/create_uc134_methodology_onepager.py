"""Create a one-page Word methodology summary for UC1, UC3, and UC4."""

from __future__ import annotations

from html import escape
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "uc1_uc3_uc4_methodology_one_page.docx"


def t(text: str) -> str:
    return escape(text, quote=False)


def r(text: str, bold: bool = False, color: str | None = None, size: int = 19) -> str:
    props = ""
    if bold:
        props += "<w:b/>"
    if color:
        props += f'<w:color w:val="{color}"/>'
    props += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
    return f"<w:r><w:rPr>{props}</w:rPr><w:t>{t(text)}</w:t></w:r>"


def p(
    text: str = "",
    *,
    style: str | None = None,
    align: str | None = None,
    bold: bool = False,
    color: str | None = None,
    size: int = 19,
    spacing_after: int = 70,
) -> str:
    ppr = ""
    if style:
        ppr += f'<w:pStyle w:val="{style}"/>'
    if align:
        ppr += f'<w:jc w:val="{align}"/>'
    ppr += f'<w:spacing w:after="{spacing_after}"/>'
    return f"<w:p><w:pPr>{ppr}</w:pPr>{r(text, bold=bold, color=color, size=size)}</w:p>"


def mixed_p(parts: list[tuple[str, bool, str | None]], *, size: int = 19, spacing_after: int = 70) -> str:
    runs = "".join(r(text, bold=bold, color=color, size=size) for text, bold, color in parts)
    return f'<w:p><w:pPr><w:spacing w:after="{spacing_after}"/></w:pPr>{runs}</w:p>'


def cell(content: str, width: int, shade: str | None = None) -> str:
    fill = f'<w:shd w:fill="{shade}"/>' if shade else ""
    return (
        "<w:tc>"
        f'<w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{fill}'
        '<w:tcMar><w:top w:w="55" w:type="dxa"/><w:left w:w="70" w:type="dxa"/>'
        '<w:bottom w:w="55" w:type="dxa"/><w:right w:w="70" w:type="dxa"/></w:tcMar></w:tcPr>'
        f"{content}</w:tc>"
    )


def table(rows: list[list[str]], widths: list[int], header: bool = True) -> str:
    out = [
        "<w:tbl><w:tblPr><w:tblStyle w:val=\"TableGrid\"/>"
        '<w:tblW w:w="0" w:type="auto"/>'
        '<w:tblBorders><w:top w:val="single" w:sz="4" w:color="8EA9C1"/>'
        '<w:left w:val="single" w:sz="4" w:color="8EA9C1"/>'
        '<w:bottom w:val="single" w:sz="4" w:color="8EA9C1"/>'
        '<w:right w:val="single" w:sz="4" w:color="8EA9C1"/>'
        '<w:insideH w:val="single" w:sz="4" w:color="8EA9C1"/>'
        '<w:insideV w:val="single" w:sz="4" w:color="8EA9C1"/></w:tblBorders></w:tblPr>'
    ]
    for i, row in enumerate(rows):
        out.append("<w:tr>")
        for value, width in zip(row, widths):
            out.append(cell(p(value, bold=i == 0 and header, size=17, spacing_after=0), width, "D9EAF4" if i == 0 and header else None))
        out.append("</w:tr>")
    out.append("</w:tbl>")
    return "".join(out)


def doc_xml() -> str:
    blue = "009FE3"
    dark = "102A43"
    body: list[str] = []
    body.append(p("Methodology: UC1, UC3, and UC4 Fraud Detection POC", align="center", bold=True, color=dark, size=30, spacing_after=80))
    body.append(
        mixed_p(
            [
                ("Objective: ", True, blue),
                (
                    "convert raw retail purchase events into causal, event-level fraud-risk signals and ranked analyst shortlists for the three completed card/device use cases. The outputs are anomaly-review candidates, not confirmed fraud labels.",
                    False,
                    None,
                ),
            ],
            size=18,
            spacing_after=80,
        )
    )

    body.append(
        table(
            [
                ["Use case", "Behavior targeted", "Final review output", "Evidence used"],
                ["UC1", "Multiple cards used on the same device", "100 events; 55 flagged devices", "Card-per-device velocity, new-card count, declines, Pattern LOW/HIGH anchors"],
                ["UC3", "AVS ZIP testing from the same device", "54 events; 25 flagged devices", "Unique ZIP velocity, ZIP changes, payment failures, compressed timing"],
                ["UC4", "Same card spreading across many devices", "250 final events; 174 devices", "Devices per card, physical-card spread, account/ZIP diversity, repeat card timing"],
            ],
            [1500, 3150, 2050, 4800],
        )
    )

    body.append(p("", spacing_after=55))
    body.append(p("End-to-End Methodology", bold=True, color=dark, size=22, spacing_after=45))
    methodology = [
        ("1. Feature engineering: ", "Raw purchase events were transformed into transaction-time features using only information available at or before the event. This avoided temporal leakage and matched how a production Pattern pipeline would operate."),
        ("2. Behavioral windows: ", "For each use case, features were calculated across short and long windows so we could compare immediate attacks with slower accumulation patterns."),
        ("3. Rule and Pattern anchoring: ", "UC1 and UC3 outputs were tied back to Pattern LOW/HIGH behavior; UC4 used feature-driven card/device spread signals because the baseline threshold was less mature."),
        ("4. Pre-model diagnostics: ", "Before model scoring, feature matrices were reviewed for PCA structure, multicollinearity/VIF risk, skew, nulls, and feature quality."),
        ("5. Ensemble scoring: ", "Each use case was scored with multiple unsupervised anomaly families so final ranking did not depend on one detector type or one raw score scale."),
        ("6. Consolidation and prioritization: ", "Per-model top results were merged by event identity, then ranked by model overlap, average within-model rank, Pattern/rule support, and analyst-readiness."),
    ]
    for head, text in methodology:
        body.append(mixed_p([(head, True, blue), (text, False, None)], size=18, spacing_after=42))

    body.append(p("Model Ensemble Architecture", bold=True, color=dark, size=22, spacing_after=45))
    body.append(
        table(
            [
                ["Family", "Basis", "Score field", "What it captures"],
                ["OOS-PCA", "Out-of-sample PCA projection", "oscore", "Global outliers in principal-component space"],
                ["REPCA", "Hotelling T² + Q statistic", "rescore", "Unusual feature combinations and reconstruction residuals"],
                ["HBA", "Histogram-based anomaly", "hbascore", "Tail placement in marginal distributions"],
                ["ECOD", "Empirical CDF outlier detection", "ecodscore", "Distributional outliers across all feature dimensions"],
            ],
            [1350, 3100, 1500, 5350],
        )
    )

    body.append(p("", spacing_after=50))
    body.append(
        mixed_p(
            [
                ("Final interpretation: ", True, blue),
                (
                    "the strongest candidates are rows where behavior is abnormal, rule/Pattern evidence is present, and several model families agree. UC1 is the cleanest model-agreement package; UC3 is the most selective; UC4 is broader but operationally clustered around recurring card/device patterns.",
                    False,
                    None,
                ),
            ],
            size=18,
            spacing_after=35,
        )
    )
    body.append(
        mixed_p(
            [
                ("Analyst use: ", True, blue),
                (
                    "review overlap count first, then entity concentration, then the underlying behavioral features. The method produces explainable triage lists for investigation rather than a black-box fraud decision.",
                    False,
                    None,
                ),
            ],
            size=18,
            spacing_after=0,
        )
    )

    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    {''.join(body)}
    <w:sectPr>
      <w:pgSz w:w="15840" w:h="12240" w:orient="landscape"/>
      <w:pgMar w:top="540" w:right="540" w:bottom="540" w:left="540" w:header="360" w:footer="360" w:gutter="0"/>
    </w:sectPr>
  </w:body>
</w:document>"""


def styles_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:sz w:val="19"/><w:szCs w:val="19"/></w:rPr>
  </w:style>
  <w:style w:type="table" w:styleId="TableGrid">
    <w:name w:val="Table Grid"/>
    <w:tblPr>
      <w:tblBorders>
        <w:top w:val="single" w:sz="4" w:color="8EA9C1"/>
        <w:left w:val="single" w:sz="4" w:color="8EA9C1"/>
        <w:bottom w:val="single" w:sz="4" w:color="8EA9C1"/>
        <w:right w:val="single" w:sz="4" w:color="8EA9C1"/>
        <w:insideH w:val="single" w:sz="4" w:color="8EA9C1"/>
        <w:insideV w:val="single" w:sz="4" w:color="8EA9C1"/>
      </w:tblBorders>
    </w:tblPr>
  </w:style>
</w:styles>"""


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(OUT, "w", ZIP_DEFLATED) as z:
        z.writestr(
            "[Content_Types].xml",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>""",
        )
        z.writestr(
            "_rels/.rels",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>""",
        )
        z.writestr(
            "word/_rels/document.xml.rels",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>""",
        )
        z.writestr("word/document.xml", doc_xml())
        z.writestr("word/styles.xml", styles_xml())
    print(OUT)


if __name__ == "__main__":
    main()
