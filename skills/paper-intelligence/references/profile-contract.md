# Common research records and classification profiles

Classification describes a paper's scientific contribution, rather than the application area of a paper that happens to cite it. Use versioned profiles to choose the appropriate axes for each field.

## Choosing a profile

- Use `ai@1.0.0` when an AI model or learning method is a primary contribution. VLA and VLM are topics or model families; Transformer is an architecture. Flow Matching can be a learning method or, in a paper studying it directly, a topic.
- Use `materials@1.0.0` for materials classes, phenomena and measurement or analysis techniques.
- Use `general@1.0.0` when no specialized profile fits. It supports disciplines, topics, methods and study types.
- A paper may have several applicable profiles without creating duplicate records. Do not assign an AI profile merely because a paper uses AI as a tool.

## Language and terminology

Write profile labels, axis labels, classification values and classification proposals in **English**, preserving original scientific names, acronyms and identifiers such as `VLA`, `Transformer` and `SigLIP`. Korean is reserved for the readable paper summary in `summary.md` and its preview; classification entries within that summary also use English or original terminology.

The presentation alias table in `display-labels.yaml` translates known historical Korean classification labels for previews, the catalog and Atlas. It does not modify stored records, controlled term IDs or approval fingerprints. Unknown names are preserved as written; add a verified English alias when needed rather than guessing a translation. Display translation is not scientific reclassification or renewed approval.

Profile selectors, filters and badges show the profile name only. Expand **Profile details** in a paper preview, catalog card or Atlas paper detail to inspect the exact `ID@version`. Stored profile keys and version-specific validation remain unchanged.

## Record structure

Each paper has one immutable `paper_id`. Record version `0.3.0` reuses the bibliography, source, rights, analysis, files, figures and revision structure; the classification block supports multiple profiles. Leave training or experiment references null when they do not apply. Record assumptions, proofs, observations or literature-selection evidence in the summary with source locators.

```yaml
schema_version: 0.3.0
# Classification excerpt from metadata.yaml
classification:
  review_status: proposed
  topic_candidates: []
  profiles:
    general@1.0.0:
      disciplines: [Condensed Matter Physics]
      topics: [Phase Transitions]
      study_types: [theory]
    materials@1.0.0:
      material_classes: [Thin Films]
      phenomena: [Phase Transitions]
```

New records default to `general@1.0.0`. Repeat bootstrap's `--profile KEY` option to initialize multiple profiles. Use `--legacy` only for a consumer that explicitly needs the earlier record format. Older tools that only support `0.2.0` cannot necessarily read `0.3.0`.

## Axes and vocabulary

[profiles.yaml](profiles.yaml) declares each `ID@version`, its axis IDs and display labels, and the `topic_axis` and `lane_axis` used for topic navigation and timeline grouping.

- When an axis defines `terms`, store only its controlled keys; the interface displays their labels.
- Without `terms`, use source-grounded, free-form English or original scientific terms.
- An empty axis means unassigned, rather than an error or an implicit “other” category.
- `topic_candidates` contains proposals, not confirmed taxonomy assignments.

To add a field, register a new profile key. Do not rename or repurpose axis IDs or controlled term keys. If meanings or allowed terms change, retain the earlier definition and publish a new version. Changing only a display language does not change a key's meaning. Both navigation axes must refer to axes defined by that profile. The registry is local data bundled with the skill; paper records cannot load executable code or remote profiles.

## Compatibility and review

The original `0.2.0` schema and `taxonomy.yaml` are frozen. The reader projects legacy records into `autonomous-driving@0.2.0` in memory, without rewriting records or review history. Reading an older record with a newer tool does not scientifically revalidate its classification.

Explicit reclassification is a separate change: show the old and new assignments, record a classification change request, and obtain fresh approval. Fingerprints use the stored classification, excluding its review status, rather than a display projection. Approvals, catalog counts and paper relationships remain attached to the single paper record, even when it has multiple profiles.

## Implementation contract

Both skills bundle the same `scripts/research_profiles.py` adapter for independent execution. Keep the copies synchronized and run the Atlas compatibility tests after changes. Paper Intelligence's `references/` directory is the source of truth for profiles, display aliases, vocabularies and record schemas.
