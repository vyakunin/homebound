# Critical Development Rules — Homebound

Homebound is a Django blog generator: it ingests your social media archives (Google+, Facebook, Twitter/X), serves a personal-archive blog, exposes a semantic-search-backed MCP server for LLM agents, and (optionally) hosts a "talk to the author" public bot widget. AGPL-3.0.

This repo contains the application code. Site-specific deployment configs, operational runbooks, and personal data live in your own private overlay repo (the maintainer's lives at `homebound-platform`). See `docs/HIGH_LEVEL_DESIGN.md`.

Cursor rules: `.claude/rules/`. See `rules_management.md` for the layout.

---

## Rule: Commit and Push Each Completed Task

When a unit of work is finished and `bazel test //tests:all` is green, commit and push it without waiting to be asked. "Don't commit yet" from the user suspends this until they lift it.

A finished task leaves `git status --porcelain` empty: every new file is committed (one-offs in `scripts/oneoff/`), gitignored, or deleted.

---

## Rule: Never Use git commit --no-verify

If the pre-commit hook fails, fix the underlying issue and try again.

---

## Rule: Ask Before Installing Tools or Using Workarounds

When a tool is missing, present options with tradeoffs. Never silently `brew install` or `apt install`.

---

## Rule: Never Run Long-Running Processes in Foreground

Background long jobs (`nohup ... > /tmp/log 2>&1 &`); foreground is fine for short tests.

---

## Rule: Do Not Pipe Long-Running Commands Through `head` / `tail -N`

Pipe to a file, then `tail -f` or `tail -N` the **file**.

---

## Rule: Audit Docker Topology Before Touching Containers on Production

`docker ps -a --format '...'` before any `down` / `stop` / `rm`. Site-specific deployment rules live in your overlay repo, not here.

---

## Rule: Use SSH Config Aliases for Remote Servers

Define aliases in `~/.ssh/config`; never hardcode IPs or key paths in scripts.

---

## Python / Django

Follow `docs/DJANGO_BLOG_DESIGN.md` and `docs/HIGH_LEVEL_DESIGN.md`. Use a venv for local work (`python3 -m venv .venv`). Keep `requirements.txt` accurate.

---

## Build System

Bazel-based. Package layout: `blog/`, `django_config/`, `extractors/`, `tests/`, `tools/`, `mcp_server/`.

- **Run tests: `bazel test //tests:all` — Bazel is the ONLY allowed test gate.**
  Do NOT run the suite via a bare `pytest` / `.venv/bin/python -m pytest`; that
  path silently diverges from the gate (it hit real PostgreSQL before the
  settings fix, and ambient `~/tokens/*` keys leaked live LLM calls into tests
  that the sandbox masks). Every test file MUST have a `//tests` target and pass
  under `bazel test //tests:all`; `bazel build //...` must exit 0. If you add a
  new module the suite imports, wire its `py_library` into the BUILD graph in the
  same change (see the `blog:sft_*` targets) — an unwired module is a broken gate,
  not a "pre-existing" excuse (`~/.claude/rules/clean_baseline.md`).
- Run server: `bazel run //:runserver` (port 8080)
- Manage commands: use the venv pattern in `docs/HIGH_LEVEL_DESIGN.md` (venv is for
  one-off management commands only — never for running the test gate).
