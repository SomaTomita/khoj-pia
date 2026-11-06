# pia-project

Our group's work for the Privacy and Big Data PIA assignment (KU Leuven, H00Y3a). This repository is a private copy of [Khoj](https://github.com/khoj-ai/khoj). Project documents and supporting scripts live in this folder. Privacy tests live in the repository's `tests/` folder so they run with Khoj's test framework.

## Where we change things

| Place | What goes there |
|---|---|
| `pia-project/` | Everything of ours (scripts, records, diagrams) |
| `tests/test_pia_*.py` | Our privacy tests, at least 2 (required by the assignment) |
| `src/` | Our fixes, kept minimal (needed for a top grade) |

Nothing else in the repository is touched, including Khoj's `docker-compose.yml`. `setup.sh` puts each machine's settings in `docker-compose.override.yml` instead, which is excluded from git on every clone.

## Contents

| Path | What it is |
|---|---|
| `SETUP-macOS.md` | How to run Khoj locally on macOS |
| `setup.sh` | One-command setup (installs, configures and starts Khoj) |
| `dev.sh` | Daily start, logs, stop and reset |
| `architecture/` | Architecture diagrams of Khoj, with the script that generates them |
| `evidence/` | Short, dated records of observed behaviour, used in the report |

## Rules

1. **Our files go in `pia-project/`.** Do not add files elsewhere in the repository, except for the two cases below.
2. **Privacy tests go in Khoj's `tests/`**, because they must run with Khoj's own test framework. Name them `tests/test_pia_*.py` so they stand out from Khoj's tests. Save new tests there, not in `pia-project/`. Add telemetry cases to `tests/test_pia_telemetry.py`.
3. **Fixes go in Khoj's `src/`**, as small as possible. Every change outside `pia-project/` and `tests/test_pia_*.py` must be listed in the report.
4. **Do not edit `docker-compose.yml`.** Local settings (the Ollama connection and the model) go in `docker-compose.override.yml`, which `setup.sh` writes and Docker Compose loads on top. `setup.sh` also adds it to `.git/info/exclude`, so it never shows up in `git status`.
5. **The analysed version is upstream commit `ae229ca8`.** Diagrams, line numbers and tests refer to this commit. Do not pull newer upstream changes without agreeing as a group.

## Local settings

`setup.sh` writes `docker-compose.override.yml` in the repository root on each machine. You never need to create or edit it by hand. With the default model it contains

```yaml
services:
  server:
    environment:
      - OPENAI_BASE_URL=http://host.docker.internal:11434/v1/
      - KHOJ_DEFAULT_CHAT_MODEL=gemma3:4b
```

The model can differ per machine (for example `llama3.2:3b` on a Mac with less RAM), which is why the file is generated rather than committed. With `BUILD_FROM_SOURCE=1` it also contains the build settings.

## Evidence

Records in `evidence/` support claims in the report, so anyone can check where a statement comes from.

- One Markdown file per observation, named `YYYY-MM-DD-topic.md`.
- Each record states the date, the Khoj version, the setup, how to reproduce it, the shortest log excerpt that shows the behaviour, and why it matters for the PIA.
- Shorten personal or identifying values (user IDs, conversation IDs) to their first 8 characters.
- Full raw logs stay local in `evidence/raw/`, which is git-ignored. They can always be recreated with `./pia-project/dev.sh logs`.
- Note when evidence comes from the prebuilt image (Khoj 1.42.10) rather than our source build, because their behaviour differs.

## Running from source

By default Khoj runs the prebuilt image `ghcr.io/khoj-ai/khoj:latest` (Khoj 1.42.10), which is older than the source in this repository. For screenshots and tests of our analysed version, build the server from source.

```bash
BUILD_FROM_SOURCE=1 ./pia-project/setup.sh
```

This adds the build settings to `docker-compose.override.yml`, so `docker-compose.yml` stays unchanged.

The build uses `docker/Dockerfile`, a copy of Khoj's `Dockerfile` with one change. It installs the Python packages at the exact versions in `uv.lock` (listed in `docker/requirements-lock.txt`) instead of letting pip pick the newest versions. With Khoj's own `Dockerfile`, pip spent a long time trying combinations of packages released after `ae229ca8` and did not finish. The server reports its version as `0.0.0+<commit>`, so screenshots and logs show which commit was built. The first build takes several minutes. The built image replaces the prebuilt one under the same name, so to go back, run `./pia-project/setup.sh` without the option and then `docker compose pull server`.
