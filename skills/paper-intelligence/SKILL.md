---
name: paper-intelligence
description: Analyze and review academic paper PDFs, create verified Korean summaries and structured metadata, build offline previews and a searchable multi-paper catalog, and record explicit human approvals. Use whenever a user asks to organize, classify, review, approve, search, or index papers in a local research repository, prepare Research Atlas records, or regenerate paper previews/catalogs.
---

# Paper Intelligence

Turn **one research paper** into a reusable, verified, local Research Atlas paper record. This skill is the paper ingestion layer, **not** the complete Research Atlas visualizer or an automated publication service.

## Required files and defaults

- Input: user-provided PDF (or metadata/abstract only, with explicitly reduced coverage). Never transmit confidential or internal PDFs to remote services without authorization.
- Output per paper: `papers/<paper_id>/metadata.yaml`, `summary.md`, `preview.html`, `figures/figure_*.png`, and `paper.pdf` if allowed; optionally `review.yaml`, private local `notes.md`, or approved `team_notes.md`.
- Repository catalog: generated `catalog.html` at the repository root. It is a derived artifact; edit metadata/review records and rebuild it rather than editing the HTML.
- Language: use concise **Korean only for the readable paper summary**, with original scientific terms at first use. Write documentation, UI labels, profiles, axes, classification values and proposals in **English or original scientific terminology**. Classification entries inside the summary also use English. Preserve approved historical records; use the display aliases in `references/display-labels.yaml` for known Korean labels instead of rewriting approval inputs.
- New records use the **0.3.0 common record** and the local registry in `references/profiles.yaml`. Read [the profile contract](references/profile-contract.md) before selecting or adding profiles. Read original 0.2.0 records without rewriting their taxonomy, IDs or approvals.
- Every factual or technical statement must be grounded in PDF text/Figure; distinguish **[원문 확인]**, **[AI 해석]**, and **[검토 필요]**.
- Rights are `unknown` until explicitly checked. Unknown rights do not block private local analysis or the `reviewed` state. Treat PDF/Figure redistribution—even on a company-only network—as a separate access-policy question; follow the organization's subscription, license, and access controls before broad sharing or publication.

## Workflow

1. **Identify source and check duplicates.** Inspect PDF size, page count, title, authors, publication/version date, DOI/arXiv ID, and existing `papers/` IDs. Decide an immutable `paper_id` (e.g., `p-arxiv-2509-11964`); do not make duplicate folders. If prior record exists, prepare a revision/diff for human approval and preserve private notes. Do not overwrite an existing record.
2. **Read and verify.** Render relevant PDF pages and visually inspect figures, captions, tables and page numbers; extract machine text where available. Read introduction, method, experiments, limitations, conclusions, relevant appendix. See `references/analysis_policy.md` for attribution and research-claim rules. For absent content write "원문에서 확인 불가", never invent page references.
3. **Bootstrap local record.** Install local dependencies via `python3 -m pip install -r requirements.txt` *only in authorized environment*. Run:

   ```bash
   python3 scripts/bootstrap_paper.py --pdf /path/to/paper.pdf --repo /path/to/research-atlas \
      --paper-id p-arxiv-2509-11964 --title "Actual verified title" \
      --author "Verified Author 1" --author "Verified Author 2" --year 2026 \
      --arxiv-id 2509.11964 --profile general@1.0.0
   ```

   This initializes safe placeholders; it does **not** perform scientific analysis. Use the correct year and identifiers for the input paper, not the example values.
4. **Fill the analysis.** Replace **all placeholders** in `summary.md` using the bootstrapped template (`assets/research_summary.md` for 0.3.0). Use the selected profile axes; leave unsupported assignments empty. Use `topic_candidates` for unapproved classification terms. Fill author-vs-analyst limitations and future-work separately. Identify the most decision-relevant evidence (e.g., theorem and assumptions, observation, synthesis or comparative result). For a quantitative comparison explain the conditions, metric directions and trade-offs in the `Key Results` section. Use a Markdown table only for directly comparable values, and put the main conclusion in a `> **핵심 해석:**` blockquote. Training and experiments otherwise get precise 1-line pointers, not exhaustive table transcription.
5. **Extract verified Figure(s).** Choose a source figure only if it helps explain this paper; a theory or review paper need not have a figure. Visually locate it, check the **caption and 1-based PDF page**. Use PyMuPDF coordinates (PDF points):

   ```bash
   python3 scripts/extract_figure.py --pdf /path/to/research-atlas/papers/<paper_id>/paper.pdf \
      --page 4 --clip 54 50 558 214 \
      --output /path/to/research-atlas/papers/<paper_id>/figures/figure_04.png
   ```

   The rectangle above is an **E2-BKI-specific demonstration**; for other PDFs, inspect pages and determine a new rectangle. Check the generated image visually and record label, page, caption, local file path, and rights in metadata. If no correct crop can be verified, record original Figure locator but no image. Do not substitute a model-generated diagram and label it "original".
6. **Create provisional relationships.** Use `references/relations.schema.json` to write `relations.jsonl` where helpful. `cites` means explicit citation. `builds_on` or `extends` needs direct textual evidence of methodological development. Keep AI-inferred associations tagged `ai_inferred`, with `review.status: proposed`. Do not make a global Atlas from one paper.
7. **Generate offline HTML** and **validate**:

   ```bash
   python3 scripts/build_preview.py --paper /path/to/research-atlas/papers/<paper_id>
   python3 scripts/validate_paper.py --paper /path/to/research-atlas/papers/<paper_id>
   ```

   Build uses inline CSS and no network resources. It renders Markdown tables as horizontally scrollable HTML tables and styles section leads, evidence lists, subheadings and blockquotes for scanability. Do not hand-edit generated `preview.html`; improve `summary.md` or `build_preview.py`, then rebuild. Validate figures and relative links; double-click `preview.html` in Chrome with network disconnected. Schema validation is **not** scientific fact-checking.
   For a summary table drawn from a single source table, put a verified inline-code locator such as `Table 16 (p.40)` in the paragraph immediately before the Markdown table. Use the **1-based physical PDF page**, not a printed page offset. The preview adds a local page link only when it finds that numbered caption on that page. For scans, ambiguous locators or unavailable PDFs, keep the plain locator; do not guess.
   For a clickable source figure, embed its image in Markdown and give the matching `original_extract` metadata entry its exact path, numbered label (e.g. `Fig. 2`) and locator (e.g. `Figure 2, PDF p.7` or `PDF p.7`). Check the image against the original. Only a matching, machine-readable numbered caption activates the link; an existing Markdown link or a redrawn figure is left alone. Rebuild old previews to pick up these offline links; the source PDF is not modified.
   To link selected **key claims** (including theorem statements and assumptions), optionally place `claim-evidence.json` beside the summary. Example: `{"summary_sha256":"<SHA-256 of UTF-8 summary text with LF newlines>","links":[{"ends_with":"unique paragraph ending as written in Markdown","label":"정리 1","page":3,"quote":"distinctive passage copied from the physical PDF page"}]}`. Visually verify that the passage supports this claim; a text match alone does not establish it. Separate the theorem's assumptions from extra conditions used only in its proof. Use two short links only if the evidence spans pages. The renderer omits a link if the summary revision, paragraph or excerpt cannot be matched. Do not link ordinary mentions or treat a link edit as human approval.
8. **Prepare human review.** Present short findings, saved paths, Figure preview, validation errors/warnings, unresolved uncertainty, and rights status. Initialize `review.yaml` with `scripts/manage_review.py --paper <paper-dir> --reviewer <human-id> init`. Never identify the AI as the human reviewer.
9. **Ask for explicit review in the Codex session.** Follow the review dialogue below. Apply confirmed corrections to `metadata.yaml`/`summary.md`, regenerate preview, and validate again. Put personal interpretation in private `notes.md`; do not leave confirmed factual corrections only in notes.
10. **Finalize only after approval.** Record content and classification approvals separately, then run `manage_review.py ... finalize`. This refuses stale approvals, open issues, or validation failures. Rebuild `preview.html` and repository `catalog.html` after finalization. Stop before shared publication. Any team publication must follow a separately approved protocol; do not add private `notes.md` to submitted bundles. New records require author approval; updates to shared records require an independent reviewer.

## Human review dialogue

Conduct review one paper at a time. Questions are decision points, not boilerplate: show the relevant content before asking, and wait for the human answer before recording approval.

1. Show the metadata and concise summary, plus validation results. Ask: **“Please review metadata.yaml and summary.md. What should be corrected or expanded?”**
2. Link the local PDF and `preview.html`. Ask: **“Does the preview accurately describe the source? Please identify any mismatch or overinterpretation.”** Offer to save personal reading observations to `notes.md`, but apply verified corrections to the source files too.
3. Show the profile ID/version, each assigned axis and its values, and unapproved candidates separately. Ask whether the classification is correct. Keep taxonomy-new ideas in `topic_candidates` until taxonomy review.
4. For a requested correction, run `manage_review.py ... request-changes --target content|classification --note <note>`, make the correction, rebuild and revalidate, then present the changed result. After the human confirms the fix, run `manage_review.py ... resolve-issue --note <exact-note>`. Do not silently discard an open issue.
5. After an unambiguous human approval, record each approval:

   ```bash
   python3 scripts/manage_review.py --paper <paper-dir> --reviewer <human-id> approve --target content
   python3 scripts/manage_review.py --paper <paper-dir> --reviewer <human-id> approve --target classification
   ```

6. Summarize validation, both approvals, and remaining issues. Ask: **“Shall I finalize this paper as locally reviewed?”** Only an affirmative answer authorizes:

   ```bash
   python3 scripts/manage_review.py --paper <paper-dir> --reviewer <human-id> finalize
   ```

`reviewed` means locally human-reviewed, not published or peer-reviewed. Never advance to `published` from this dialogue. If reviewed content or classification changes later, record a change request, return the affected state to draft/proposed, and obtain fresh approval.

## Multi-paper catalog

Build or refresh the offline catalog after adding, correcting, reviewing, or finalizing papers:

```bash
python3 scripts/build_catalog.py --repo /path/to/research-atlas
```

The catalog scans `papers/*/metadata.yaml` and provides text search, year/venue/status/source-sharing filters, classification facets, review queues, warnings, and links to each preview/PDF. Rights/source-sharing state is informational and must not count as a review blocker or core validation warning. Folder hierarchy is not taxonomy; keep immutable paper IDs as storage folders and use metadata for discovery. Report records that fail to load instead of omitting them silently.

## Quality gates

- Original vs inferred claims and author-stated vs analyst-inferred limitations are separated.
- Any extracted image is visibly the correct Figure, with actual page and caption location recorded.
- Training and experiment references point to existing section/table/page numbers; avoid hallucinating metrics.
- Validate assignments against their exact versioned profile; do not force a paper into the application area of a paper that cites it.
- `python3 scripts/validate_paper.py` passes. Warnings (e.g., unknown rights, unreviewed taxonomy) must be reported, not hidden.
- `review.yaml` contains a real human decision before `analysis.status: reviewed`; approval fingerprints must still match current content and classification.
- `catalog.html` is rebuilt after any metadata, review, or paper-set change and remains fully offline.
- Output HTML is offline and read-only; images and PDF use local relative links, not external CDNs or `fetch()`.
- No approval is fabricated and no shared files are silently overwritten.

## Resources

- `references/display-labels.yaml`: English presentation aliases for historical labels; never modifies stored classifications.
- `references/analysis_policy.md`: evidence, figures, uncertainty and failure modes. Read for every analysis.
- `references/metadata.schema.json`, `references/relations.schema.json`, `references/taxonomy.yaml`: legacy 0.2 metadata/taxonomy and unchanged relationship contract.
- `references/review.schema.json`: local human-review record and approval-history contract.
- `assets/research_summary.md` (0.3) and `assets/summary_template.md` (legacy): version-specific Korean summary structure.
- `scripts/bootstrap_paper.py`: initial workspace/metadata, never overwrite.
- `scripts/extract_figure.py`: visually guided crop, not semantic detection.
- `scripts/build_preview.py`: local Chrome preview renderer.
- `scripts/validate_paper.py`: structural and asset validation.
- `scripts/manage_review.py`: review initialization, change requests, fingerprinted approvals and finalization.
- `scripts/build_catalog.py`: searchable offline multi-paper index generated from metadata and review state.
- `evals/evals.json`: realistic prompts for qualitative evaluation and iteration.
