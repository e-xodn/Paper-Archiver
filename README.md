# Paper Archiver

![A researcher asks a question; Paper Lookup finds sources, Paper Intelligence links claims to evidence, a human approves the record, and Research Atlas maps connections that suggest the next experiment.](docs/figures/paper-archiver-skills.svg)

Turn a research question into a reading list, a set of papers you have checked, and a map of how they relate. This repository provides **Paper Intelligence** and **Research Atlas**. The discovery step uses **Paper Lookup**, a separate skill by K-Dense Inc. Your PDFs, notes, reviews and generated HTML live in a separate, private workspace.

## Try it with one question

Suppose your team asks: *What evidence shows that adding geometry supervision helps object detection?*

1. **Find papers** with K-Dense’s [Paper Lookup](https://github.com/K-Dense-AI/scientific-agent-skills/tree/main/skills/paper-lookup). Ask: “Find three papers that compare detection with and without geometry supervision. Return source links and say which comparisons you could verify.” If you already have a PDF, start at step 2.
2. **Read one paper** with [Paper Intelligence](skills/paper-intelligence/SKILL.md). Provide a PDF you can access and ask: “Build a local preview. Identify the comparison, training conditions and exceptions, and point me to the figure or table.” Open the generated `preview.html` beside the PDF. Summaries default to Korean; this guide is in English.
3. **Review the evidence yourself.** Check the claims, numbers and proposed links. Request corrections or explicitly approve the items you checked. A citation is not evidence that one method builds on another. Local approval is not permission to publish a PDF or figure.
4. **Explore the connections** with [Research Atlas](skills/research-atlas/SKILL.md). After reviewing more than one paper, ask: “Build the reviewed Atlas in my private workspace. Show related papers by topic and let me inspect the evidence for each edge.” Open the generated `atlas/index.html`, not the empty HTML template in the skill. Follow a connection and ask what experiment could distinguish the two approaches.

The same workflow applies to theory papers: ask for the theorem, assumptions and a counterexample or boundary case instead of an architecture diagram or leaderboard.

## Set up locally

Use a skill-aware agent and Python 3.11 or newer. Copy [paper-intelligence](skills/paper-intelligence/) and [research-atlas](skills/research-atlas/) into your agent’s skill directory, keeping their names and contents together. For online discovery, install [Paper Lookup from K-Dense](https://github.com/K-Dense-AI/scientific-agent-skills/tree/main/skills/paper-lookup) separately and make sure `curl` is available. You do not need Paper Lookup to review a PDF you already have or to build an Atlas. Keep your paper archive outside this repository.

From the root of this distribution on Linux or macOS:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r skills/paper-intelligence/requirements.txt -r skills/research-atlas/requirements.txt
```

Paper Lookup uses public scholarly APIs; some endpoints need credentials or offer higher limits with them. Supply any credentials through your local environment, never through a tracked file or HTML output. The paper previews, catalog and Atlas can be opened offline after generation.

## What is safe to share?

This distribution includes skill instructions, scripts, schemas, templates, tests and the workflow illustration. It does not contain a research library or a live demo with someone’s papers. The root [ignore file](.gitignore) allows only explicitly listed paths; it does not inspect edits inside those paths. Review the file list **and the diff** before publishing.

## License and attribution

The two skills maintained here, this documentation and the [workflow illustration](docs/figures/paper-archiver-skills.svg) are released under the [MIT License](LICENSE).

[Paper Lookup](https://github.com/K-Dense-AI/scientific-agent-skills/tree/main/skills/paper-lookup) is a separate project by K-Dense Inc., linked here rather than redistributed. Its [upstream MIT license](https://github.com/K-Dense-AI/scientific-agent-skills/blob/main/LICENSE.md) applies to that skill. Neither license grants rights to third-party papers or figures processed with these tools.
