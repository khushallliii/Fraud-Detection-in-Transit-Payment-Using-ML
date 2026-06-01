"""Create a one-page speaker-style methodology Word document."""

from __future__ import annotations

from html import escape
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "uc1_uc3_uc4_methodology_speaker_page.docx"


def text(value: str) -> str:
    return escape(value, quote=False)


def run(value: str, *, bold: bool = False, size: int = 24, color: str = "1F2933") -> str:
    props = f'<w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/><w:color w:val="{color}"/>'
    if bold:
        props += "<w:b/>"
    return f"<w:r><w:rPr>{props}</w:rPr><w:t>{text(value)}</w:t></w:r>"


def para(value: str, *, title: bool = False, after: int = 170, justify: bool = True) -> str:
    align = "center" if title else ("both" if justify else "left")
    size = 32 if title else 23
    color = "102A43" if title else "1F2933"
    return (
        f'<w:p><w:pPr><w:jc w:val="{align}"/><w:spacing w:after="{after}" w:line="300" w:lineRule="auto"/></w:pPr>'
        f'{run(value, bold=title, size=size, color=color)}</w:p>'
    )


def document_xml() -> str:
    paragraphs = [
        para("UC1, UC3, and UC4 Methodology Speaker Notes", title=True, after=220, justify=False),
        para(
            "For these three use cases, our methodology was to move from raw purchase activity into a clean, event-level fraud-risk view that an analyst can actually review. We focused on UC1, UC3, and UC4 because they are all card and device behavior problems: UC1 looks for many cards being used on the same device, UC3 looks for AVS ZIP-code testing from the same device, and UC4 looks for the same card spreading across many devices. The goal was not to declare confirmed fraud automatically. The goal was to create a ranked, explainable shortlist of suspicious events.",
        ),
        para(
            "The first step was feature engineering. We transformed raw purchase events into behavioral features using only the data that would have been available at the time of each transaction. That is important because it prevents temporal leakage and makes the process closer to how a production fraud pipeline would work. For each use case, we calculated rolling-window signals such as card counts, ZIP velocity, decline behavior, device spread, account spread, physical-card reuse, and time since previous related activity. These features allowed us to compare both fast attacks and slower accumulation patterns.",
        ),
        para(
            "After building the feature matrices, we anchored the work back to business-readable behavior. For UC1, we used the multiple-cards-per-device Pattern signals. For UC3, we used ZIP-velocity LOW and HIGH Pattern signals. For UC4, where the baseline threshold was less mature, we used card/device spread behavior to define the suspicious population. Before running the anomaly models, we also reviewed the feature quality using statistical checks such as PCA structure, multicollinearity, skew, null values, and feature distribution. This helped confirm that the model inputs were meaningful and not just noisy columns.",
        ),
        para(
            "The modeling approach used an ensemble rather than a single algorithm. Each use case was scored with multiple unsupervised anomaly families: OOS-PCA, REPCA, HBA, and ECOD. These models look for different types of abnormal behavior. OOS-PCA captures global outliers in principal-component space, REPCA captures unusual feature combinations and reconstruction residuals, HBA captures rare histogram or tail behavior, and ECOD captures empirical distribution outliers across the feature set. Using all four families gave us a stronger view than relying on one score alone.",
        ),
        para(
            "Finally, we consolidated the model outputs into analyst-ready review lists. We did not treat every raw score as directly comparable, because each model family has its own score scale. Instead, we prioritized events by model overlap, average within-model rank, Pattern or rule support, and the strength of the underlying behavioral features. In the final outputs, UC1 produced a clean 100-event shortlist, UC3 produced a very selective 54-event shortlist, and UC4 produced a 250-event shortlist with strong recurring card and device clusters. Overall, the methodology gives us an explainable triage process: start with model agreement, then review entity concentration, then inspect the behavior behind each event.",
            after=0,
        ),
    ]
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    {''.join(paragraphs)}
    <w:sectPr>
      <w:pgSz w:w="12240" w:h="15840"/>
      <w:pgMar w:top="720" w:right="720" w:bottom="720" w:left="720" w:header="360" w:footer="360" w:gutter="0"/>
    </w:sectPr>
  </w:body>
</w:document>"""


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
</Types>""",
        )
        z.writestr(
            "_rels/.rels",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>""",
        )
        z.writestr("word/document.xml", document_xml())
    print(OUT)


if __name__ == "__main__":
    main()
