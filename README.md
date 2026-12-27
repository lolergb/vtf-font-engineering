# VTF Font Engineering

Glyphs scripts and AI skills for font production, maintained by **Lole Román / Variable Type Foundry**.

Each skill is a self-contained workflow with its own instructions, scripts,
references and tests. The repository starts with one beta; more skills can be
added independently as they become ready to share.

[Download the PANOSE beta](https://github.com/lolergb/vtf-font-engineering/releases/tag/glyphs-panose-v0.1.0-beta.1)

## Glyphs scripts

### Smooth Selected Node

Shift-click one or more on-curve nodes in the active layer and run the script
to smooth both sides of each selected node. You can select nodes on different
contours. Two adjacent selected nodes share one pair of handles on their
common segment. A single Undo restores the whole selection's edit.

A mixed selection is smoothed together. If every selected interior node is
already smooth between two curves, running the script again makes them all
corners. Handles and open-path endpoints are skipped as selection targets.

[Download Smooth Selected Node.py](https://raw.githubusercontent.com/lolergb/vtf-font-engineering/main/scripts/glyphs/Smooth%20Selected%20Node.py)

The same file works in Glyphs 3 and 4. Repeat these steps in each version you use:

1. Save the download as `Smooth Selected Node.py`.
2. In Glyphs, choose **Script → Open Scripts Folder** and copy the file there.
3. Press **⌘⌥⇧Y** to reload the Script menu.
4. In Edit View, select the on-curve nodes and choose **Script → Smooth Selected Node**.

To run the same script on another node, select that node and press **⌘⌥R**
(Command + Option + R). Glyphs repeats the last script you ran from the menu.

For a dedicated shortcut, open **Glyphs → Settings → Shortcuts**, find
**Smooth Selected Node**, and test your chosen keys in Edit View. In Glyphs
4.1.1, **⌃⌥↩** (Control + Option + Return) appeared in Settings but did not
trigger the script in our Edit View test. The menu command and **⌘⌥R** both
produced two curves with four handles when tested on two straight segments.

See the [Glyphs script installation guide](https://handbook.glyphsapp.com/scripts/).

## Available skills

| Skill | Purpose | Status | Requirements |
|---|---|---|---|
| [glyphs-panose](skills/glyphs-panose/SKILL.md) | Inspect a Glyphs source, justify its ten PANOSE fields, apply a plan to a copy and produce a visual HTML report. | Beta | A local AI agent, macOS, Glyphs and `glyphs-cli`; Python 3 for offline helpers. |

PANOSE classification uses the agent's visual judgment supported by measurements.
It is not a standalone optical classifier. The bundled references work without
the original book or an internet connection. Unknown fields can remain `Any`;
mechanical validation is not a claim of optical accuracy.

## Install with your agent

Tell your local agent:

> Instálame esto: https://github.com/lolergb/vtf-font-engineering

Or: **“Install this repository's PANOSE skill for me.”** The agent should read
[INSTALL.md](INSTALL.md), detect its actual host, install the complete skill and
check the Glyphs runtime. [AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md) point
agents to the same instructions. No manual copying is needed when the agent has
local filesystem and command access.

The installer supports Codex and Claude Code destinations and an explicit skills
directory for other hosts. A local model needs an agent that exposes those tools;
a web chat or cloud sandbox does not automatically control the user's Mac.
Missing paid software, license activation or OS consent can still require the user.
The guide handles normal setup and reports those specific blockers honestly.

For manual installation, the release ZIP still contains the complete skill folder.
Keep its scripts, references and agent metadata together. Private memory is separate.

Example request:

> Use glyphs-panose to inspect this saved Glyphs source, propose its PANOSE
> values and generate the visual report. Show which fields remain uncertain.

To apply values, explicitly ask the agent to configure PANOSE for the desired
styles. Normal output is a new source copy; inspecting a font is not permission
to overwrite its original.

Native execution has been exercised with **Glyphs 4.1.1 and glyphs-cli 0.7.0**.
Other combinations need their own verification. This repository does not bundle Glyphs, glyphs-cli, font editors or an AI model.
The agent installation guide can set up a missing free CLI in an isolated user
runtime; paid app/license choices remain explicit.

## Private learning

A configured private memory records new decisions as unverified observations.
Documented human or independent reviews can make individual fields reusable as
precedents. Repetitions do not increase confidence; conflicts and revoked reviews
are excluded. This does not train the model or rewrite the general rules.

Memory is optional and stored outside the installed skill. The repository and
release ZIPs contain no private cases, reviewer registry or configuration. Each
user creates their own memory if they want it. Read the
[private-memory contract](skills/glyphs-panose/references/private-memory.md).

## Validation and releases

Run the repository checks without Glyphs or network access:

```sh
python3 tools/check.py
```

The PANOSE beta includes **97 passing software tests**: 57 existing checks and 40
private-memory checks. The repository adds **28 installer tests** for host paths,
updates, backups, integrity and runtime status. Reviewers in the memory tests are simulated. See
[validation and limits](docs/validation.md) for what this does and does not prove.

Each skill has independent release tags, for example
`glyphs-panose-v0.1.0-beta.1`. Attach its standalone ZIP and SHA-256 to that release;
keep source code in the repository. The public file list inside each skill controls
what is packaged. See [contributing](CONTRIBUTING.md) and [changelog](CHANGELOG.md).

## License and credits

Original code and documentation are available under the [MIT license](LICENSE).
Third-party font illustrations retain their original notices; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). No commercial font source, font
binary, PDF book or private QA corpus is distributed here.
