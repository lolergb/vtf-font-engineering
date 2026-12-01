# Install this repository — instructions for the agent

When the user says **“Instálame esto” / “Install this”** and provides this repository,
carry out the installation. Do not turn the steps below into a checklist for the
user to execute. The entry point is:

https://github.com/lolergb/vtf-font-engineering

This guide applies to Codex, Claude Code and other local agents. A model provider
is not an agent host: Claude in another editor is not necessarily Claude Code,
and an Ollama model alone does not provide filesystem or terminal tools.

## 1. Establish the environment and choose the skill

Use facts available in your running environment: client identity, OS, file and
terminal tools, configuration and any destination explicitly requested by the
user. Do not guess the client from a model name or from folders left by other apps.

Read `catalog.json`. Install the named skill. If the user only gave this repository
and the catalog has one skill, select it automatically: currently `glyphs-panose`.
If multiple unrelated skills are available and no selection can be inferred, ask
one concise selection question. Do not silently install the entire catalog.

You need local file and command access to do this task. If you only have a web chat
or a cloud sandbox without access to the user's Mac, explain that specific limit.
Installing files in a cloud container does not install them on the user's machine.
Use an already configured local bridge if it exposes the needed capabilities; do
not create new remote access or ask for API keys just to install this skill.

## 2. Obtain one consistent source checkout

Use the agent's repository/download tools or clone the public repository into a
new work directory. No GitHub account or token is needed for public reads.

```sh
git clone https://github.com/lolergb/vtf-font-engineering.git <new-work-directory>
```

Record the checkout's commit. Read this guide and run the installer, catalog and
skill files from that same checkout; do not mix independently fetched versions.
The current `main` contains the installation tools; older skill release tags can
predate them. For the current catalog release, the installer validates each file
against its pinned hashes. Do not execute a remote script by piping a URL to a shell.

If the user supplied only the standalone skill ZIP, preserve it, obtain this
repository's installation guide and compare its version/checksum with the catalog.
If they match, install the catalog's verified payload. If a deliberately selected
older version differs, keep that choice and use the host's supported skill installer
for that version; do not call it the latest release.

## 3. Install for the actual host

Python 3 is needed to run the installer. If it is missing, use an already available
package manager to install it within the user's granted permissions. Do not install
an unrelated package manager, change system Python or disable OS protections.
An OS consent or unavailable prerequisite is a concrete blocker to report.

Run from the checkout root. Choose the host yourself from step 1:

```sh
# Codex: uses CODEX_HOME/skills, or ~/.codex/skills by default.
python3 tools/install.py --agent codex

# Claude Code: personal skills in ~/.claude/skills.
python3 tools/install.py --agent claude

# Other hosts: use their actual supported skills directory.
python3 tools/install.py --agent generic --skills-dir /absolute/host/skills-directory
```

`--skills-dir` overrides the default for any host, including custom Claude
configuration or an explicitly requested project-local skills directory. The
installer appends the skill's name. Do not invent a universal discovery directory
for local models. If an unknown host cannot register skills, it can read the complete
`SKILL.md` and referenced files directly, but that is session use, not verified
persistent installation. Report this distinction instead of fabricating registration.

The installer checks hashes, stages a complete copy, verifies the result and leaves
other skills and private memory alone. Repeating an identical installation returns
`already_installed` without rewriting it.

If a different version exists, inspect its version and local differences. For an
ordinary upgrade covered by “install this”, rerun with `--upgrade`: the previous
folder is moved intact into `~/.local/share/vtf-font-engineering/backups/`, outside
client skill discovery. Report the backup path. If local customizations require a
choice the request does not settle, ask only about that conflict. Symlinked installs
are preserved; reconcile their real source rather than replacing the link blindly.

The script installs only skill files. It does not install a model or edit any font.

## 4. Resolve runtime requirements autonomously

The JSON result separates `installation` from `runtime`. Exit code **2** means the
skill files may already be installed but the native engine is not ready. Read the
result; do not repeatedly copy files or report total failure/success without it.

PANOSE's native operations require macOS, Glyphs and `glyphs-cli`. The installer
finds the CLI on PATH or in the per-user runtime below and prefers one unambiguous
Glyphs 4 app. It tests a native import and the serialization API with plugins off,
without loading input fonts, exporting files or touching open documents.

### CLI missing

If `glyphs-cli` is absent, install the tested **0.7.0** into an isolated user runtime
using Python's standard venv. This is a free dependency of the requested install;
proceed within granted tool permissions. Use the existing managed runtime if it
already exists; do not overwrite an unrelated environment.

```sh
VTF_CLI_ENV="$HOME/.local/share/vtf-font-engineering/runtime/glyphs-cli"
python3 -m venv "$VTF_CLI_ENV"
"$VTF_CLI_ENV/bin/python" -m pip install 'glyphs-cli==0.7.0'
python3 tools/install.py --doctor-only --cli "$VTF_CLI_ENV/bin/glyphs"
```

Do not use `sudo pip`, `--break-system-packages` or upgrade an already working CLI
as part of a routine skill install. A dependency-install failure should be resolved
from its actual error; stop after a bounded retry rather than changing unrelated
system settings.

Use the CLI's recorded absolute path in subsequent skill commands, or prepend its
`bin` directory to PATH for that command process. No shell-profile edit is required.
Store that execution hint using the host's supported local setup/memory mechanism
when available; do not overwrite a user's existing global instructions.

### App missing or ambiguous

Use `glyphs version list` and `glyphs version resolve --help` to identify installed
apps, then rerun the doctor with an explicit `--app /absolute/Glyphs.app`.
The helper's tested pair is Glyphs **4.1.1** and CLI **0.7.0**; another version is
reported separately, even if the basic engine probe passes.

If Glyphs or its native Python runtime is absent, inspect the official setup path
and the actual error. Installing a skill cannot buy or activate a Glyphs license.
Do not accept a paid license, enroll in a trial or change an existing Glyphs
installation without the corresponding user choice. Complete the skill installation
and report the specific remaining prerequisite. This is the exception to zero-step
setup, not a reason to hand the user all the routine commands above.

On Windows/Linux or in a remote Linux sandbox, distinguish reading the skill and
running its ordinary Python helpers from running the Glyphs engine on a Mac.

## 5. Verify the installation and the agent's access

1. Check the returned destination, file count and version. The installer verifies
   every installed public file, not just the presence of `SKILL.md`.
2. Obtain a successful native doctor result, or explicitly retain its blocker.
3. Read the installed `SKILL.md` through your own tools. Confirm that the host can
   discover it using its documented listing/invocation mechanism. Codex loads a
   newly installed skill on the next turn; Claude Code supports `/glyphs-panose`.
   Do not claim to have tested another client merely because its folder was created.
4. Check whether your current model/tools can inspect the bundled SVG proofs
   (render them with available image/browser tools if necessary). If visual input
   is unavailable, state that autonomous optical classification is not ready.
   Software installation and numeric checks do not replace the visual judgment.
5. Save a private installation receipt with `--receipt <new-absolute-json-path>`
   outside the checkout and installed skill; for example under
   `~/.local/share/vtf-font-engineering/installations/`. The command does not
   overwrite receipts. Use `--doctor-only` for a fresh runtime receipt after fixing
   a missing dependency. Keep the receipt and runtime paths out of Git commits.

No font needs to be edited to install or verify the tool. A later PANOSE request
has its own source identity, scope and copy/verification procedure.

## 6. Finish with a short, accurate result

Tell the user which skill/version was installed, which host can load it, whether
Glyphs is ready, and how to ask for its first task. Mention a backup or an unresolved
prerequisite only when present. Example when all checks actually passed:

> Installed glyphs-panose for Claude Code. The Glyphs engine check passed. You can
> now ask: “Inspect the PANOSE of this saved Glyphs source and show the visual report.”

Do not label the full workflow tested on a local model or Claude unless it was
actually run there. This installer tests file installation and native prerequisites,
not optical accuracy. Private learning is optional: preserve existing configuration;
leave it disabled on a fresh machine until real reviewer identities are available.
Do not import the maintainer's memory or fabricate a trusted reviewer to finish setup.

## Primary setup references

- [Claude Code skill discovery](https://code.claude.com/docs/en/skills).
- [Official Glyphs CLI announcement](https://forum.glyphsapp.com/t/command-line-tool-for-glyphs/36022).
- [Glyphs CLI 0.7.0 package and usage](https://pypi.org/project/glyphs-cli/0.7.0/).

The deterministic installer and regression cases are `tools/install.py` and
`tools/test_install.py`. Their host-path tests are fixtures; they are not claims of
running a paid model or an independent optical review.
