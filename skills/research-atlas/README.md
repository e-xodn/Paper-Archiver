# Research Atlas

Explore a local paper archive as an interactive research map. Research Atlas turns [Paper Intelligence](../paper-intelligence/README.md) records into an offline interface for navigating topics, following research over time, and inspecting the evidence behind connections between papers.

Use it after reading and organizing papers to see how their questions, methods and results relate, and to decide what to investigate next.

## Features

- **Profile-aware navigation.** Scope the map, filters and timeline to a versioned classification profile. Interdisciplinary papers appear in each applicable profile while retaining a single paper identity.
- **Topic maps and timelines.** Browse papers by research topic and follow their chronology, with timeline lanes defined by the selected profile.
- **Interactive relationship explorer.** Search topic hubs, inspect related papers and direct neighbors, zoom, pan and drag nodes, or enable a force layout. Select an edge to inspect its rationale and evidence location.
- **Visible evidence and review state.** Keep source-backed relationships distinct from AI-inferred associations, and citations distinct from claims of methodological inheritance. Evidence type, relationship review and source access are represented separately.
- **Review-aware builds.** The default map includes records that meet the content and classification review checks. A separate draft mode lets you inspect unfinished work under a persistent DRAFT banner.
- **Classification proposals without editing papers.** Preview additional profile assignments using an explicit draft overlay. Remove the option to return to the saved classifications.
- **Optional local discovery candidates.** Include a supplied candidate file in draft mode to consider papers you have not yet ingested. This imports local data; it does not run online searches.
- **Offline output and SVG snapshots.** Open the generated HTML locally, follow available paper preview/PDF links, and export a network view as SVG. A separate share mode produces standalone HTML with original asset links disabled.
- **Build diagnostics.** Inspect a JSON report of selected records, asset states and warnings, including unsupported profiles or conflicting records.

## Setup

Use Python 3.11+, the packages in [requirements.txt](requirements.txt), and a compatible Paper Intelligence installation. Atlas reads its schemas, classification registry and review contract. See the [input contract](references/input-contract.md) for supported record versions and formats.

Place this directory in your agent's skill directory, preserving its contents. The agent workflow is in [SKILL.md](SKILL.md). From this skill directory, in an activated virtual environment:

```bash
python -m pip install -r requirements.txt
```

Your archive should already contain Paper Intelligence records under `papers/<paper_id>/`. Paper Lookup is optional; Atlas can work entirely from existing local records.

## Build your first map

Ask your agent:

> Use Research Atlas to build a map from my local Paper Intelligence archive. Show the topic navigation, timeline and paper connections, and report any records excluded by review or validation checks.

Or run the builder directly:

```bash
python scripts/build_atlas.py \
  --repo /path/to/archive \
  --pi /path/to/paper-intelligence
```

Open `/path/to/archive/atlas/index.html`. Each output directory also contains `build_report.json`. Keep the local Atlas beside `papers/` so links to available previews, PDFs and figures resolve. Rebuild after changing records; the map is a generated snapshot.

### Build modes

| Mode | Options | Output | Purpose |
| --- | --- | --- | --- |
| Reviewed | Default | `atlas/index.html` | Explore records with valid current approvals and no open review issues. |
| Draft | `--include-drafts` | `atlas-draft/index.html` | Inspect unfinished records with a persistent draft label. |
| Share | `--share` | `atlas-share/index.html` | Export reviewed text as standalone HTML without original asset links. |

Add `--proposal NAME.json` to a draft build to read an overlay from `proposals/NAME.json`. Add `--discovery` to a draft build to read `discovery/candidates.json`. The [input contract](references/input-contract.md) defines both formats and their constraints.

## How records and relationships are handled

The builder validates records using the selected Paper Intelligence installation. Default and share builds check content and classification approvals against current fingerprints; drafts must be explicitly requested. Revision selection, duplicate identifiers and invalid records are handled with diagnostics rather than silently merging conflicting papers.

Paper relationships come from each selected record's `relations.jsonl`. An explicit citation does not establish that one method extends another. The explorer exposes the saved rationale, evidence and review status so you can assess that distinction yourself. A bibliographic reference may appear as a stub without a full paper record.

Atlas reads paper records and leaves their metadata, classifications, approvals and private notes unchanged. Private notes and raw review notes are excluded from its output. Share mode omits PDFs and figure files and disables original asset links; review the exported titles, excerpts and relationship rationales before sharing them.

**Language:** navigation, profile labels, axes and classification terms use English or original scientific names. Korean paper summaries remain reading content; known historical classification labels are translated for display without rewriting approved records.

## Related resources

- [Paper Intelligence](../paper-intelligence/README.md): create summaries, evidence records, previews and human review history.
- [Input contract](references/input-contract.md): supported schemas, eligibility rules, revisions, proposals and discovery candidates.
- [Builder](scripts/build_atlas.py): command-line entry point; run with `--help` for options.
