# AGENTS.md — awsomecli

Guidelines for AI agents working in this repository.

## Project overview

`awsomecli` is a Python CLI tool for interacting with AWS services with an improved UX layer on top of the standard AWS CLI.

## Key conventions

- Language: Python
- Entry point: `awsomecli/`
- Tests: `tests/`
- Dependencies managed via `pyproject.toml`

## Working in this repo

- Run `bd list` before starting any feature work — it is the canonical issue and feature backlog.
- All user-facing prompts that present a list of choices must support fuzzy/prefix type-to-filter selection (see issue awsomecli-gm9).
- Do not add comments that restate what the code does; only add comments for non-obvious WHY.

## Issue tracking

Issues and feature requests are tracked with the `beads` (`bd`) CLI. Common commands:

```
bd list              # show open issues
bd show <id>         # show issue detail
bd create            # create a new issue
bd close <id>        # close an issue
```
