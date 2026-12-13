# PLOS resubmission files

- Main upload: `RLC_PLOS.pdf` (17 pages), with tables and figure captions but no embedded figures.
- Reading copy: `RLC_PLOS_illustrated.pdf` (18 pages), with figures embedded. Do not use it as the main upload.
- Figures: `figures/Fig1.tif` to `Fig3.tif`. All are Arial, 300-dpi, RGB, single-page LZW TIFF files. EPS and PDF versions remain available in the working folder.
- Supporting Information: `S1_Appendix.pdf`, `S1_Table.pdf`, `S1_Fig.pdf`, `S2_Fig.pdf`, `S3_Fig.pdf`, and `S1_Data.json` in `supporting_information/`. Their captions are listed after the manuscript references.
- The reviewer response is a draft requiring final author approval and page/line references. Author declarations to confirm are listed in `AUTHOR_CONFIRMATIONS.md`.
- `RLC_PLOS.tex`, `sn-bibliography.bib`, `plos2025.bst` and the compiled BBL provide the manuscript source. Tectonic can build the main PDF; standard pdfLaTeX/BibTeX is also supported by the source's engine guard.
- The full repository's `compile_manuscript.py` builds both manuscript copies and supporting text. Figure reproduction requires the repository result inputs and Arial installed; the builder is `build_manuscript_figures.py` in this working folder.

The manuscript was rewritten using completed results, not new experiments. Broad correction effectiveness, a live WikiChat baseline and confirmatory held-out validation are not claimed. Formal declarations, coauthor approval and code-licence/release checks remain author responsibilities before upload. Nothing has been submitted to the journal.
