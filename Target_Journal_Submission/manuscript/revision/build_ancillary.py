#!/usr/bin/env python3
"""Response to Reviewers, revised cover letter, highlights, title page and declarations for the resubmission.

The cover letter, highlights, title page and declarations start from the SUBMITTED files (base/), so the authors' own edits
(author block, affiliation, corresponding author, formatting) are kept; only content that has to change is changed.
"""
import copy
import os
import subprocess
import sys

import docx
from docx.shared import Cm, Pt
from docx.enum.text import WD_COLOR_INDEX

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "manuscript", "build"))
import docx_utils  # noqa: E402

BASE = os.path.join(HERE, "base")
OUT = os.path.join(HERE, "out")
TITLE = ("What can a pilot set tell about a calibration learning curve? An observability limit of the cross-validation path "
         "for sample-size planning in spectroscopy")
OLD_TITLE = "What can a pilot set tell about a calibration learning curve? An observability limit for sample-size planning in spectroscopy"
DATE = "17 December 2026"
AI_TEXT = ("During the preparation of this work the authors used Claude (Anthropic) in order to assist with literature screening, code "
           "development and drafting and language editing of the manuscript text. After using this tool, the authors reviewed and edited the "
           "content as needed, re-ran and checked all analyses, verified every reference against Crossref, DataCite or arXiv, and take full "
           "responsibility for the content of the published article.")


def pdf(path):
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", os.path.dirname(path), path], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def set_text(p, text):
    """Replace the text of a paragraph, keeping the formatting of its first run."""
    runs = p.runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


def insert_after(p, text):
    new = copy.deepcopy(p._p)
    p._p.addnext(new)
    q = docx.text.paragraph.Paragraph(new, p._parent)
    set_text(q, text)
    return q


# ------------------------------------------------------------------------------------------------ response letter
def response():
    md = os.path.join(HERE, "response", "Response_to_Reviewers.md")
    out = os.path.join(OUT, "Response_to_Reviewers.docx")
    subprocess.run(["pandoc", md, "-f", "markdown+tex_math_dollars+pipe_tables", "-o", out,
                    "--reference-doc", os.path.join(ROOT, "manuscript", "build", "reference_aca.docx")], check=True)
    d = docx.Document(out)
    docx_utils.set_metadata(d, "Response to Reviewers")
    for s in d.sections:
        s.page_height = Cm(29.7); s.page_width = Cm(21.0)
        s.left_margin = s.right_margin = Cm(2.5); s.top_margin = s.bottom_margin = Cm(2.3)
        docx_utils._add_page_number(s)           # no line numbers in the letter
    # reviewer comments (block quotes): shaded, indented, with a left rule
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    for p in d.paragraphs:
        if p.style.name == "Block Text":
            ppr = p._p.get_or_add_pPr()
            shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "EEF2F8")
            bdr = OxmlElement("w:pBdr"); left = OxmlElement("w:left")
            for k, v in (("val", "single"), ("sz", "18"), ("space", "8"), ("color", "2A78D6")):
                left.set(qn(f"w:{k}"), v)
            bdr.append(left); ppr.append(bdr); ppr.append(shd)
            p.paragraph_format.left_indent = Cm(0.4); p.paragraph_format.right_indent = Cm(0.2)
            p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(4)
            for r in p.runs:
                r.font.size = Pt(10.5)
    for p in d.paragraphs:
        p.paragraph_format.line_spacing = 1.15
    d.save(out)
    pdf(out)
    return out


# ------------------------------------------------------------------------------------------------ cover letter
def cover_letter():
    d = docx.Document(os.path.join(BASE, "01_Cover_Letter_submitted.docx"))
    P = d.paragraphs
    assert P[5].text.startswith("22 November 2026")
    set_text(P[5], DATE)
    assert P[7].text.startswith("The Editors")
    set_text(P[7], "The Editors\nAnalytica Chimica Acta\nManuscript ACA-26-5781 (revised version)")
    set_text(P[9], "Dear Editors,")
    # paragraph 10 has three runs: plain, italic title, plain
    r = P[10].runs
    r[0].text = "Thank you for the opportunity to revise our manuscript, now entitled "
    r[1].text = f"“{TITLE}”"
    r[2].text = ". We are grateful to both reviewers; their reports identified weaknesses in the scope of our claims, and the revision changes the paper accordingly."
    bodies = [
        ("The first version proved a limit for the pilot's cross-validation path, yet some statements implied a limit for the pilot data. "
         "It also proposed a forecaster that was not shown to beat the pilot's own cross-validated error, and a campaign case study with targets that were known to be attainable. "
         "We agree with these points. Proposition 1 is now an exact, graded statement of detectability, and we concede that identical noiseless paths would imply identical models, "
         "so the limit is one of stability. Proposition 2 is replaced by a two-point lower bound that holds for any pair of models, and Proposition 3 separates the information in the labelled pilot data from "
         "that in the cross-validation path. We computed the size of the limit for every task and pilot size: it is real but modest (a worst-case log error of at most 0.07 for a 25-sample pilot, "
         "against forecast errors of 0.13–0.35). The labelled data hold more information than the path, but a full-data marginal-likelihood forecaster was not more accurate."),
        ("We added the analyses that the reviewers requested. B-RPM and its competitors now forecast actual PLS learning curves from the pilot alone. The assumption that directions of large variance carry the signal "
         "was tested with simulated scatter-dominated, band-limited and anti-aligned signals. The conditions under which B-RPM is more accurate than the no-improvement rule are mapped by extrapolation ratio and pilot size. "
         "The single-shot case study was replaced by nested sequential campaigns with independently specified accuracy targets, more than half of which cannot be reached at the budget, "
         "compared with five simple sequential strategies. We report the outcomes as they came out. B-RPM does not improve on the pilot's own error for the RMSEP level, for ridge or PLS, "
         "and it forecasts the gain better only from about fourfold extrapolation. In the sequential campaigns, B-RPM-guided planning reached attainable targets about as often as simple doubling (68% versus 72%), "
         "but spent 8% of the budget on unattainable targets where doubling spent 99%. The success rates of 72% and 88% of the first version are no longer presented as evidence for campaigns."),
        ("The enclosed files are the response to the reviewers, the revised manuscript with the changes highlighted and a clean copy, the revised supplementary material (new Tables S31–S38 and Supplementary Note 5), "
         "the figures, the highlights and the graphical abstract. The design of the sequential study was fixed and recorded before its outcomes were computed (Supplementary Note 5); the other additions are exploratory and are labelled as such. "
         "The new analyses that need the raw spectra again cover 33 of the 38 tasks, because two data archives could not be downloaded again; this is stated in the manuscript. All data are public, and the complete code will be made available on request."),
        ("The manuscript has not been published and is not under consideration elsewhere. All authors approved the revised version and declare no competing interests. The use of generative AI tools during the preparation of the work is declared in the manuscript."),
    ]
    set_text(P[11], bodies[0]); set_text(P[12], bodies[1]); set_text(P[13], bodies[2]); set_text(P[14], bodies[3])
    out = os.path.join(OUT, "Cover_Letter.docx")
    d.save(out); pdf(out)
    return out


# ------------------------------------------------------------------------------------------------ highlights
def highlights():
    lines = ["A pilot's cross-validation path only weakly constrains the gain from more samples.",
             "The limit is graded and modest: at most 0.07 log error for a 25-sample pilot.",
             "Pilot data hold more information than the path, but marginal likelihood did not help.",
             "B-RPM forecasts the gain better than no-improvement, but not the RMSEP level.",
             "Guided planning spent 8% of the budget on unattainable targets; doubling, 99%."]
    for l in lines:
        assert len(l) <= 85, (len(l), l)
    d = docx.Document(os.path.join(BASE, "02_Highlights_submitted.docx"))
    P = d.paragraphs
    for p, l in zip(P[1:6], lines):
        set_text(p, l)
    out = os.path.join(OUT, "Highlights.docx")
    d.save(out); pdf(out)
    return out, lines


# ------------------------------------------------------------------------------------------------ title page, declarations
def title_page():
    d = docx.Document(os.path.join(BASE, "04_Title_Page_submitted.docx"))
    P = d.paragraphs
    assert P[1].text.strip() == OLD_TITLE
    set_text(P[1], TITLE)
    assert "Identifiability" in P[9].text
    set_text(P[9], P[9].text.replace("Identifiability", "Observability"))
    out = os.path.join(OUT, "Title_Page.docx")
    d.save(out); pdf(out)
    return out


def declarations():
    outs = []
    d = docx.Document(os.path.join(BASE, "09_Declaration_of_Competing_Interest_submitted.docx"))
    P = d.paragraphs
    assert OLD_TITLE in P[1].text
    set_text(P[1], f"Manuscript title: {TITLE}")
    assert P[6].text.startswith("Date:")
    set_text(P[6], f"Date: {DATE}")
    o = os.path.join(OUT, "Declaration_of_Competing_Interest.docx"); d.save(o); pdf(o); outs.append(o)
    d = docx.Document(os.path.join(BASE, "10_Declaration_of_Generative_AI_Use_submitted.docx"))
    P = d.paragraphs
    assert OLD_TITLE in P[1].text
    set_text(P[1], f"Manuscript title: {TITLE}")
    set_text(P[2], AI_TEXT)
    o = os.path.join(OUT, "Declaration_of_Generative_AI_Use.docx"); d.save(o); pdf(o); outs.append(o)
    return outs


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    print(response()); print(cover_letter()); print(highlights()); print(title_page()); print(declarations())
