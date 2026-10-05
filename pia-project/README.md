# pia-project

Our group's work for the Privacy and Big Data PIA assignment (KU Leuven, H00Y3a). This repository is a private copy of [Khoj](https://github.com/khoj-ai/khoj). Everything we add lives in this folder, so it stays separate from Khoj's own files.

## Where we change things

| Place | What goes there |
|---|---|
| `pia-project/` | Everything of ours (scripts, records, diagrams) |
| `tests/test_pia_*.py` | Our privacy tests, at least 2 (required by the assignment) |
| `src/` | Our fixes, kept minimal (needed for a top grade) |

`docker-compose.yml` also changes on each machine, because `setup.sh` edits it, but it is never committed. Nothing else in the repository is touched.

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
2. **Privacy tests go in Khoj's `tests/`**, because they must run with Khoj's own test framework. Name them `tests/test_pia_*.py` so they stand out from Khoj's tests.
3. **Fixes go in Khoj's `src/`**, as small as possible. Every change outside `pia-project/` and `tests/test_pia_*.py` must be listed in the report.
4. **Do not commit `docker-compose.yml`.** `setup.sh` edits it locally on each machine to point Khoj at Ollama. The committed version stays identical to upstream.
5. **The analysed version is upstream commit `ae229ca8`.** Diagrams, line numbers and tests refer to this commit. Do not pull newer upstream changes without agreeing as a group.

## Evidence

Records in `evidence/` support claims in the report, so anyone can check where a statement comes from.

- One Markdown file per observation, named `YYYY-MM-DD-topic.md`.
- Each record states the date, the Khoj version, the setup, how to reproduce it, the shortest log excerpt that shows the behaviour, and why it matters for the PIA.
- Shorten personal or identifying values (user IDs, conversation IDs) to their first 8 characters.
- Full raw logs stay local in `evidence/raw/`, which is git-ignored. They can always be recreated with `./pia-project/dev.sh logs`.
- Note when evidence comes from the prebuilt image (Khoj 1.42.10) rather than our source build, because their behaviour differs.

## Running from source

The default `docker-compose.yml` runs the prebuilt image `ghcr.io/khoj-ai/khoj:latest` (Khoj 1.42.10), which is older than the source in this repository. For screenshots and tests of our analysed version, build the server from source.

1. In `docker-compose.yml`, in the `server` service, comment out `image: ghcr.io/khoj-ai/khoj:latest` and uncomment `build:` and `context: .`.
2. Run `docker compose up -d --build database sandbox search server`.
