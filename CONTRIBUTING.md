# Contributing

Keep each production skill under `skills/<name>/` with a clear `SKILL.md`, its
required resources and reproducible tests. A user must be able to install one
skill without the rest of the repository.

For a new skill, document purpose, requirements, expected inputs, output files,
known limits and whether it edits font sources. Mark its maturity explicitly in
the catalog. Do not copy every installed personal or third-party skill into this
repository; review ownership, dependencies and private data first.

For changes to an existing skill:

1. Explain the problem and expected behavior.
2. Make changes in the repository copy and update the public file list where
   needed. Keep private memory and font sources outside the repository.
3. Run `python3 tools/check.py` and any native checks required by the change.
4. State what was tested and what remains uncertain. Software tests do not
   independently adjudicate an optical decision.
5. Update `CHANGELOG.md`. Release each skill separately with its own tag, ZIP and
   SHA-256; preserve the previous release.

A shared optical correction needs the exact field, sample, observed feature,
reasoning and review provenance. Share only evidence that you have permission to
publish. Never upload confidential font sources, private memories, a PDF book,
credentials or local reports containing private paths.

For a bug report, include the skill version, OS, Glyphs/glyphs-cli versions where
relevant, the operation attempted and a minimal authorized reproduction. Avoid
posting full commercial fonts or private memory databases in public issues.
