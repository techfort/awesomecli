# awsomecli — Claude Code instructions

See [AGENTS.md](AGENTS.md) for project conventions and architecture overview.

## Issue tracking

This project uses `bd` (beads) for issue tracking. Quick reference:

```bash
bd list               # show open issues
bd show <id>          # view issue details
bd create             # create a new issue
bd close <id>         # close an issue
bd prime              # full workflow context
```

## Build & test

```bash
pip install -e ".[dev]"
pytest
```
