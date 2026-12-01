# PANOSE beta: validation and limits

Snapshot: 2026-12-01. Skill build `2026.12.01-memory.1`.
Release tag: `glyphs-panose-v0.1.0-beta.1`.

## Reproducible software checks

The standalone skill contains 97 passing tests: 57 existing tests for rules,
edge cases, anatomy and visual reporting, plus 40 new private-memory tests.
Run `python3 tools/check.py` from the repository root.

The memory tests cover unverified observations, repeated errors, idempotency,
field-level verification, self-review rejection, evidence hashes, schema changes,
conflicts, revocation, altered evidence, private configuration, report integration
and public ZIP exclusion. They cover Latin Text, Handwritten, Decorative and
Symbol family schemas. Reviewer identities and attestations are synthetic fixtures.

A separate local CLI replay exercised seven stages in fresh processes:

1. An observation does not appear as a verified reference.
2. A proposed correction does not appear as a verified reference.
3. An accepted simulated review enables its field.
4. Ten repeated wrong observations do not displace it.
5. A conflicting accepted review excludes the case.
6. Revoking the conflicting review restores the other reference.
7. Revoking the remaining review removes it.

That replay used an existing real-font capture, but its reviews were simulated.
Its private ledger and input corpus are not distributed. The public tests cover
these same state transitions using self-contained fixtures.

## Optical evidence and remaining limits

Earlier local work exercised twelve ad hoc variants copied from four VTF QA
families, with 26 scoped assertions, and twelve new Google Fonts families with
120 recorded field decisions, including 22 abstentions (`Any`). That iteration
was reviewed by the same agent. Private VTF sources and QA captures are excluded.

Agreement with a font's pre-existing PANOSE is not an accuracy score. No broad,
independently adjudicated optical benchmark is claimed. A new-machine installation
and independent review of real-font classifications remain useful beta feedback.

The memory code checks provenance and evidence binding, not human identity or
optical truth. A mistaken trusted review can still become a bad precedent; it
needs a documented correction and revocation. Private files use local filesystem
permissions but are not encrypted.

## Sharing boundary

The public skill is independent of the maintainer's private memory. It contains
no private review history or production-font corpus. Test memories are temporary
and separate. Commercial or confidential fonts must not be attached to public
issues; describe the problem or provide an authorized minimal reproduction.
