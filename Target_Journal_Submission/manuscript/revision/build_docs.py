#!/usr/bin/env python3
"""Build the revised manuscript (clean and change-highlighted) as DOCX and PDF from the assembled Markdown."""
import os
import subprocess
import sys

from docx import Document
from docx.enum.text import WD_COLOR_INDEX

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "manuscript", "build"))
import docx_utils  # noqa: E402

OUT = os.environ.get("REV_OUT", os.path.join(HERE, "out"))


def build_one(md_name, docx_name, highlight):
    md = os.path.join(HERE, md_name)
    docx = os.path.join(OUT, docx_name)
    subprocess.run(["pandoc", md, "-f", "markdown+tex_math_dollars+pipe_tables+implicit_figures", "-o", docx,
                    "--reference-doc", os.path.join(ROOT, "manuscript", "build", "reference_aca.docx"), "--resource-path", ROOT], check=True)
    docx_utils.postprocess(docx)
    if highlight:
        d = Document(docx)
        if "Revised" in [s.name for s in d.styles]:
            d.styles["Revised"].font.highlight_color = WD_COLOR_INDEX.YELLOW
        W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        from docx.text.run import Run
        n = 0
        for r in d.element.body.iter(W + "r"):          # direct highlight so that every renderer (Word, LibreOffice) shows it
            rs = r.find(W + "rPr/" + W + "rStyle")
            if rs is not None and rs.get(W + "val") == "Revised":
                Run(r, None).font.highlight_color = WD_COLOR_INDEX.YELLOW; n += 1
        d.save(docx)
        print("highlighted runs:", n)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", OUT, docx], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return docx


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    print(build_one("manuscript_revised_clean.md", "Revised_Manuscript_clean.docx", False))
    print(build_one("manuscript_revised_marked.md", "Revised_Manuscript_changes_highlighted.docx", True))
