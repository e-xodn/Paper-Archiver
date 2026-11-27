# Paper Intelligence

Turn a research paper PDF into a structured, source-grounded record you can read, review and reuse. Paper Intelligence guides a skill-aware agent through reading the paper, writing a concise summary, checking figures and results, and preparing an offline preview for human review.

Use it to build a personal literature archive, compare evidence across papers, or prepare records for [Research Atlas](../research-atlas/README.md).

## Features

- **Evidence-grounded summaries.** Capture the research question, contribution, method, key results, assumptions, limitations and future work. Separate source-confirmed statements from AI interpretation and unresolved questions. Support theory, empirical, simulation, review and resource papers.
- **Structured paper records.** Store bibliographic metadata, identifiers, source locations, analysis state and classification in YAML alongside a Markdown summary. Stable paper IDs and duplicate checks keep records organized.
- **Classification across research fields.** Use versioned profiles for general research, AI, materials science or other registered fields. A paper can have multiple profiles; proposed terms remain separate from confirmed assignments. See the [profile contract](references/profile-contract.md).
- **Verified figures and PDF navigation.** Crop figures from the source PDF and record their captions and physical page numbers. Offline previews can link supported figure and table references back to the local PDF when the renderer verifies the corresponding numbered caption.
- **Readable offline previews.** Generate a per-paper HTML page with formatted sections, tables, figures and evidence locators, using local assets without external stylesheets or scripts.
- **Explicit human review.** Track content and classification approvals separately, record correction requests, and use fingerprints to detect stale approvals. Finalization checks validation, current approvals and unresolved issues.
- **Searchable library catalog.** Generate an offline catalog with text search, classification facets, year/venue/status filters, review queues and links to each paper's preview and available PDF.
- **Relationship records.** Record citations and proposed connections between papers with evidence and review status for later exploration in Research Atlas.

## How it works

1. Provide a PDF and choose a paper ID and classification profile.
2. The agent reads the paper and checks relevant pages, figures, tables and appendices.
3. It writes the metadata and summary, extracts useful verified figures, then builds and validates the preview.
4. You check the summary against the original, request corrections, and explicitly approve the content and classification.
5. The agent finalizes the local review record and refreshes the preview and catalog.

Example request:

> Use Paper Intelligence to analyze this PDF in my local archive. Summarize its contribution, comparison conditions and limitations, cite the relevant pages, and build an offline preview. Show me the proposed classification and any uncertainty for review.

**Language:** readable paper summaries are written in Korean with original scientific terms. Documentation, navigation and classification labels use English or original terminology. Historical Korean classifications are displayed through English aliases without changing stored records or approvals.

## Setup and command-line helpers

Use a skill-aware agent such as Codex or Claude Code, Python 3.10+, and the packages in [requirements.txt](requirements.txt). Place this directory in your agent's skill directory, preserving its contents. The workflow instructions are in [SKILL.md](SKILL.md). If you also use Research Atlas, use Python 3.11+.

From this skill directory, in an activated virtual environment:

```bash
python -m pip install -r requirements.txt

# Initialize a record; replace the example metadata with the actual paper's details.
python scripts/bootstrap_paper.py \
  --pdf /path/to/paper.pdf \
  --repo /path/to/archive \
  --paper-id my-paper \
  --title "Actual paper title" \
  --author "Actual author" \
  --year 2026 \
  --profile general@1.0.0

# After the agent has filled in and checked the record:
python scripts/build_preview.py --paper /path/to/archive/papers/my-paper
python scripts/validate_paper.py --paper /path/to/archive/papers/my-paper
python scripts/build_catalog.py --repo /path/to/archive
```

Open `papers/my-paper/preview.html` or the archive's `catalog.html` in a browser. Keep the generated pages alongside their local assets so relative links resolve.

The scripts initialize, render and validate records. Scientific reading and interpretation are performed by the agent and checked by you; running the bootstrap command alone creates placeholders, not a completed analysis. Structural validation does not verify scientific correctness.

## Output

```text
archive/
├── catalog.html
└── papers/<paper_id>/
    ├── metadata.yaml
    ├── summary.md
    ├── preview.html
    ├── paper.pdf           # when retained locally
    ├── figures/            # when verified crops are useful
    ├── review.yaml         # human review history and approvals
    ├── relations.jsonl     # optional paper relationships
    └── notes.md            # optional private reading notes
```

Generated HTML is read-only: update the source records and rebuild it. A locally reviewed record is not a peer-reviewed publication or permission to redistribute source PDFs and figures. Source access and redistribution rights are tracked separately from content review.

## Explore further

- [Analysis policy](references/analysis_policy.md): evidence, attribution, uncertainty and figures.
- [Classification profiles](references/profile-contract.md): profile selection, multiple assignments and extensions.
- [Research Atlas](../research-atlas/README.md): explore a collection of paper records through topics, timelines and evidence-backed connections.
