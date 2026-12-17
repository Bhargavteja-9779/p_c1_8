#!/usr/bin/env python3
"""Assemble the revised-submission package (folder + zip) for ACA-26-5781 from manuscript/revision/out and the figures."""
import os
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "out")
MS = os.path.join(ROOT, "manuscript")
PKGROOT = os.path.join(ROOT, "submission_package_revision")
NAME = "ACA-26-5781_Revised_Submission"
PKG = os.path.join(PKGROOT, NAME)

FIGS = {1: os.path.join(MS, "figures_submission", "Figure_1.pdf"),
        2: os.path.join(MS, "figures_submission", "Figure_2.pdf"),
        3: os.path.join(MS, "figures_submission", "Figure_3.pdf"),
        4: os.path.join(MS, "figures_submission", "Figure_4.pdf"),
        5: os.path.join(ROOT, "figures", "Fig5_graded_observability.pdf"),          # new in the revision
        6: os.path.join(MS, "figures_submission", "Figure_5.pdf"),
        7: os.path.join(MS, "figures_submission", "Figure_6.pdf"),
        8: os.path.join(ROOT, "figures", "Fig9_sequential_campaigns.pdf")}          # new (replaces the single-shot case-study figure)

COPY = [("Cover_Letter.docx", "01_Cover_Letter.docx"), ("Cover_Letter.pdf", "01_Cover_Letter.pdf"),
        ("Response_to_Reviewers.docx", "02_Response_to_Reviewers.docx"), ("Response_to_Reviewers.pdf", "02_Response_to_Reviewers.pdf"),
        ("Highlights.docx", "03_Highlights.docx"),
        ("Title_Page.docx", "05_Title_Page.docx"), ("Title_Page.pdf", "05_Title_Page.pdf"),
        ("Revised_Manuscript_changes_highlighted.docx", "06_Revised_Manuscript_changes_highlighted.docx"),
        ("Revised_Manuscript_changes_highlighted.pdf", "06_Revised_Manuscript_changes_highlighted.pdf"),
        ("Revised_Manuscript_clean.docx", "07_Revised_Manuscript_clean.docx"),
        ("Revised_Manuscript_clean.pdf", "07_Revised_Manuscript_clean_reference.pdf"),
        ("Supplementary_Material_clean.docx", "09_Supplementary_Material.docx"),
        ("Supplementary_Material_clean.pdf", "09_Supplementary_Material.pdf"),
        ("Supplementary_Material_changes_highlighted.docx", "09b_Supplementary_Material_changes_highlighted.docx"),
        ("Supplementary_Material_changes_highlighted.pdf", "09b_Supplementary_Material_changes_highlighted.pdf"),
        ("Declaration_of_Competing_Interest.docx", "10_Declaration_of_Competing_Interest.docx"),
        ("Declaration_of_Competing_Interest.pdf", "10_Declaration_of_Competing_Interest.pdf"),
        ("Declaration_of_Generative_AI_Use.docx", "11_Declaration_of_Generative_AI_Use.docx"),
        ("Declaration_of_Generative_AI_Use.pdf", "11_Declaration_of_Generative_AI_Use.pdf")]

README = """ACA-26-5781 -- REVISED SUBMISSION PACKAGE (Analytica Chimica Acta, major revision)
Title: What can a pilot set tell about a calibration learning curve? An observability limit of the cross-validation path
       for sample-size planning in spectroscopy
Authors: Bhargav Teja P N, Vani Rajasekar (corresponding author)
Prepared: 17 December 2026

WHAT TO UPLOAD (file -> submission-system item)
  01_Cover_Letter.docx ................................ Cover letter / comments to the editor
  02_Response_to_Reviewers.docx ....................... Response to reviewers (point-by-point)
  06_Revised_Manuscript_changes_highlighted.docx ...... "Revised manuscript with changes marked" (changes in yellow)
  07_Revised_Manuscript_clean.docx .................... "Manuscript" (clean file; the _reference.pdf is a rendering for checking only)
  08_Figures/Figure_1..8 (.pdf vector, .tif 600 dpi) .. Figures (Figure 5 and Figure 8 are new; see below)
  09_Supplementary_Material.docx ...................... Supplementary material (new: Tables S31-S38, Supplementary Note 5);
                                                        09b_... shows the new items highlighted (for the editor/reviewers, optional)
  03_Highlights.docx .................................. Highlights (5 bullets, each <= 85 characters)
  04_Graphical_Abstract/ .............................. Graphical abstract (updated text; pdf, png, tif)
  05_Title_Page.docx .................................. Title page (author details)
  10_Declaration_of_Competing_Interest.docx ........... Declaration of interests
  11_Declaration_of_Generative_AI_Use.docx ............ Declaration of generative AI use (see check 3 below)
  (Suggested reviewers are not needed for a revision; the file of the first submission is not repeated.)

FIGURE MAP (revised manuscript -> file)
  Fig. 1 workflow; Fig. 2 theory validity; Fig. 3 compatible-set examples; Fig. 4 observability (unchanged);
  Fig. 5 graded observability (NEW); Fig. 6 bias by horizon and Fig. 7 cross-family transfer (formerly Figs 5 and 6);
  Fig. 8 sequential campaigns (NEW; replaces the single-shot case-study figure of the first version).

WHAT CHANGED (details in 02_Response_to_Reviewers)
  - Theory: graded detectability (Prop. 1), identical noiseless paths imply identical models (Remark), two-point lower bound
    (Prop. 2), data-level divergence (Prop. 3); every statement is now about the cross-validation path.
  - New experiments: size of the limit per task (Table S31), B-RPM-ML (Table S34), PLS forecasts from the pilot (Table 4, S33), PLS latent
    variables (Table S32), scatter/band misspecification simulation (Table S35), conditions of use (Table 5, S38), nested sequential
    campaigns (Table 6, Fig. 8, S36-S37, Supplementary Note 5).
  - The conclusions are narrower: B-RPM does not beat the pilot's own error on the RMSEP level (ridge or PLS); in sequential campaigns it
    does not raise the probability of reaching an attainable target above that of doubling, but recognises unattainable targets early.

PLEASE CHECK BEFORE SUBMITTING (these need the authors, not the software)
  1. Author block, affiliation, e-mail and corresponding-author status were taken from your submitted files. The CRediT statement of the first
     submission still contained a placeholder for the second author; it now reads "Vani Rajasekar: Supervision, Validation, Writing - review &
     editing". Please confirm or correct it. Add ORCID iDs if the system asks for them.
  2. The cover letter and the declaration of interests are dated 17 December 2026; change the date if you submit later.
  3. The AI declaration was rewritten to describe the use of Claude as it actually took place in this project (literature screening, code
     development, drafting and language editing, with the authors re-running and checking all analyses). Your submitted declaration said
     "limited assistance with literature search and language refinement" and that the authors developed the code themselves. Please make sure
     that the final statement is true for your own work, then use the same text in the manuscript and in file 11.
  4. Data and code: "will be made available on request" was kept from your submitted version. Supplementary Note 5 cites two commit
     identifiers of the project repository as the dating of the pre-specified sequential study; if you want reviewers to verify them, deposit the
     repository (e.g. Zenodo) and add the DOI to the Data availability statement.
  5. The new analyses that re-process raw spectra (PLS forecasts, B-RPM-ML, latent-variable study, real-pilot divergences) cover 33 of the 38
     tasks because the Eigenvector Research archives (tablets, CGL) could not be downloaded in the revision environment. If you can obtain them,
     re-run code/experiments/pls_forecast.py, brpm_ml.py and observability_analysis.py to extend them to all 38 tasks.
"""


def main():
    shutil.rmtree(PKGROOT, ignore_errors=True)
    os.makedirs(PKG)
    for s, t in COPY:
        shutil.copy(os.path.join(OUT, s), os.path.join(PKG, t))
    fd = os.path.join(PKG, "08_Figures"); os.makedirs(fd)
    for i, src in FIGS.items():
        shutil.copy(src, os.path.join(fd, f"Figure_{i}.pdf"))
        subprocess.run(["pdftoppm", "-r", "600", "-singlefile", "-tiff", "-tiffcompression", "lzw", src, os.path.join(fd, f"Figure_{i}")], check=True)
    ga = os.path.join(PKG, "04_Graphical_Abstract"); os.makedirs(ga)
    shutil.copy(os.path.join(MS, "Graphical_Abstract.pdf"), ga)
    shutil.copy(os.path.join(MS, "Graphical_Abstract.png"), ga)
    subprocess.run(["pdftoppm", "-r", "300", "-singlefile", "-tiff", "-tiffcompression", "lzw", os.path.join(MS, "Graphical_Abstract.pdf"),
                    os.path.join(ga, "Graphical_Abstract")], check=True)
    open(os.path.join(PKG, "00_README_Upload_Guide.txt"), "w").write(README)
    z = os.path.join(PKGROOT, NAME + ".zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for dp, _, fs in os.walk(PKG):
            for f in sorted(fs):
                p = os.path.join(dp, f)
                zf.write(p, os.path.join(NAME, os.path.relpath(p, PKG)))
    print("package:", z, os.path.getsize(z) // 1024, "KiB")


if __name__ == "__main__":
    main()
