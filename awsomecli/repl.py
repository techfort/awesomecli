"""
Interactive REPL powered by prompt_toolkit.
Launched when `awsomecli` is invoked with no arguments in a TTY.
"""
from __future__ import annotations

import shlex
from pathlib import Path
from typing import TYPE_CHECKING

from prompt_toolkit import PromptSession
from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.completion import NestedCompleter
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.history import FileHistory
from prompt_toolkit.styles import Style

if TYPE_CHECKING:
    from awsomecli.context import AppContext

# ── Tab-completion tree ───────────────────────────────────────────────────────

_COMPLETIONS = {
    "ecs": {
        "clusters": None, "services": None, "tasks": None,
        "info": None, "scale": None, "restart": None,
        "stop": None, "events": None, "logs": None, "exec": None,
    },
    "s3": {
        "buckets": None, "ls": None, "cd": None,
        "get": None, "put": None, "presign": None, "rm": None, "cat": None,
    },
    "lambda": {
        "functions": None, "invoke": None, "logs": None, "env": None,
        "info": None,
    },
    "sqs": {
        "queues": None, "info": None, "peek": None, "consume": None,
        "send": None, "purge": None, "redrive": None,
    },
    "cw": {
        "log-groups": None, "streams": None, "tail": None,
        "search": None, "alarms": None, "alarm-history": None,
    },
    "ctx": {"clear": {
        "ecs":        {"cluster": None, "service": None, "task": None},
        "s3":         {"bucket": None, "prefix": None},
        "lambda":     {"function": None},
        "sqs":        {"queue": None},
        "cloudwatch": {"log-group": None, "log-stream": None, "alarm": None},
    }},
    "alias": {"list": None, "set": None, "rm": None},
    "config": {"set": {"profile": None, "region": None}},
    # Short forms — usable without the service prefix once context is set
    "clusters": None, "services": None, "tasks": None,
    "scale": None, "restart": None, "stop": None, "events": None, "exec": None,
    "buckets": None, "ls": None, "cd": None, "get": None, "put": None,
    "presign": None, "rm": None, "cat": None,
    "functions": None, "invoke": None, "env": None,
    "queues": None, "peek": None, "consume": None, "send": None, "purge": None,
    "log-groups": None, "streams": None, "tail": None, "alarms": None,
    # Ambiguous — need service prefix, but still tab-complete as a reminder
    "info": None, "logs": None,
    "help": None,
    "exit": None,
    "quit": None,
}

_STYLE = Style.from_dict(
    {
        "bracket": "#666666",
        "region": "#5f9fd7 bold",
        "sep": "#555555",
        "ctx-label": "#87d787",
        "prompt-arrow": "#888888",
    }
)

# ── Prompt builder ────────────────────────────────────────────────────────────

def _ecs_label(ctx: AppContext) -> str | None:
    arn = ctx.state.get("context.ecs.cluster_arn")
    if not arn:
        return None
    cluster = ctx.aliases.display(arn)
    svc_arn  = ctx.state.get("context.ecs.service_arn")
    svc_name = ctx.state.get("context.ecs.service_name")
    if svc_name:
        svc = (
            (ctx.aliases.resolve(svc_arn) if svc_arn else None)
            or ctx.aliases.resolve(svc_name)
            or ctx.aliases.find_by_suffix(svc_name)
            or svc_name
        )
        return f"ecs:{cluster}/{svc}"
    return f"ecs:{cluster}"


def _s3_label(ctx: AppContext) -> str | None:
    bucket = ctx.state.get("context.s3.bucket")
    if not bucket:
        return None
    label = ctx.aliases.resolve(bucket) or ctx.aliases.find_by_suffix(bucket) or bucket
    prefix = (ctx.state.get("context.s3.prefix") or "").strip("/")
    return f"s3:{label}" + (f"/{prefix}" if prefix else "")


def _lambda_label(ctx: AppContext) -> str | None:
    fn = ctx.state.get("context.lambda.function_name")
    if not fn:
        return None
    label = ctx.aliases.resolve(fn) or ctx.aliases.find_by_suffix(fn) or fn
    return f"λ:{label}"


def _sqs_label(ctx: AppContext) -> str | None:
    url = ctx.state.get("context.sqs.queue_url")
    if not url:
        return None
    return f"sqs:{ctx.aliases.display(url)}"


def _cw_label(ctx: AppContext) -> str | None:
    lg = ctx.state.get("context.cloudwatch.log_group")
    return f"cw:{lg}" if lg else None


_SERVICE_LABEL = {
    "ecs": _ecs_label,
    "s3": _s3_label,
    "lambda": _lambda_label,
    "sqs": _sqs_label,
    "cw": _cw_label,
}


def _build_prompt(ctx: AppContext) -> FormattedText:
    parts: list[tuple[str, str]] = [("class:bracket", "awsome [")]
    parts.append(("class:region", ctx.state.region))

    if ctx.active_service:
        # Focused mode: show only the active service
        label_fn = _SERVICE_LABEL.get(ctx.active_service)
        label = label_fn(ctx) if label_fn else None
        if label:
            parts += [("class:sep", " | "), ("class:ctx-label", label)]
    else:
        # Overview mode (no command run yet): show all services that have context
        for label_fn in _SERVICE_LABEL.values():
            label = label_fn(ctx)
            if label:
                parts += [("class:sep", " | "), ("class:ctx-label", label)]

    parts.append(("class:bracket", "]"))
    parts.append(("class:prompt-arrow", "> "))
    return FormattedText(parts)


# ── Built-in REPL commands ────────────────────────────────────────────────────

def _cmd_ctx(ctx: AppContext, args: list[str]):
    """ctx [clear [service [entity]]]"""
    from rich.console import Console
    from rich.table import Table
    from rich import box
    console = Console()

    if args and args[0] == "clear":
        service = args[1] if len(args) > 1 else None
        entity  = args[2] if len(args) > 2 else None
        try:
            ctx.state.clear_context(service, entity)
        except ValueError as exc:
            console.print(f"[red]Error:[/red] {exc}")
            return
        what = " ".join(filter(None, [service, entity])) or "all"
        console.print(f"[green]✓[/green] Context cleared: [bold]{what}[/bold]")
        return

    context = ctx.state.all_context()
    t = Table(title="Current Context", box=box.ROUNDED)
    t.add_column("Service", style="bold cyan")
    t.add_column("Key")
    t.add_column("Value")

    has_any = False
    for svc_name, values in context.items():
        for key, val in values.items():
            if val:
                display = ctx.aliases.display(val) if isinstance(val, str) and val else str(val)
                t.add_row(svc_name, key, display)
                has_any = True

    if has_any:
        console.print(t)
    else:
        console.print("[dim]No context set.[/dim]")


def _cmd_alias(ctx: AppContext, args: list[str]):
    from rich.console import Console
    from rich.table import Table
    from rich import box
    console = Console()

    if not args or args[0] == "list":
        pairs = ctx.aliases.list_all()
        if not pairs:
            console.print("[dim]No aliases defined.[/dim]")
            return
        t = Table(box=box.SIMPLE)
        t.add_column("Alias", style="bold cyan")
        t.add_column("Resource ID", style="dim")
        for alias, rid in pairs:
            t.add_row(alias, rid)
        console.print(t)

    elif args[0] == "set" and len(args) >= 2:
        alias_name = args[1]
        # Figure out what the "current" resource is based on recent context
        # Try ECS cluster first, then others
        resource_id = (
            ctx.state.get("context.ecs.cluster_arn")
            or ctx.state.get("context.lambda.function_name")
            or ctx.state.get("context.sqs.queue_url")
            or ctx.state.get("context.s3.bucket")
        )
        if not resource_id:
            console.print("[yellow]![/yellow] No active resource to alias. Select a resource first.")
            return
        ctx.aliases.register(resource_id, alias_name)
        console.print(f"[green]✓[/green] Aliased [bold]{alias_name}[/bold] → {resource_id}")

    elif args[0] == "rm" and len(args) >= 2:
        ctx.aliases.remove_by_alias(args[1])
        console.print(f"[green]✓[/green] Alias [bold]{args[1]}[/bold] removed.")

    else:
        console.print("[dim]Usage: alias list | alias set <name> | alias rm <name>[/dim]")


def _cmd_config(ctx: AppContext, args: list[str]):
    from rich.console import Console
    console = Console()

    if len(args) >= 3 and args[0] == "set":
        key, value = args[1], args[2]
        if key == "profile":
            ctx.state.profile = value
            ctx.invalidate_clients()
            console.print(f"[green]✓[/green] Profile → [bold]{value}[/bold]")
        elif key == "region":
            ctx.state.region = value
            ctx.invalidate_clients()
            console.print(f"[green]✓[/green] Region → [bold]{value}[/bold]")
        else:
            console.print(f"[red]Unknown config key:[/red] {key}")
    else:
        console.print(
            f"Profile: [bold]{ctx.state.profile}[/bold]  "
            f"Region: [bold]{ctx.state.region}[/bold]"
        )


def _print_help():
    from rich.console import Console
    from rich.table import Table
    from rich import box
    console = Console()
    t = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    t.add_column(style="bold cyan", no_wrap=True)
    t.add_column(style="dim")
    t.add_row("ecs  clusters|services|tasks|info|scale|restart|stop|events|logs|exec", "ECS")
    t.add_row("s3   buckets|ls|cd|get|put|presign|rm|cat", "S3")
    t.add_row("lambda  functions|invoke|info|logs|env", "Lambda")
    t.add_row("sqs  queues|info|peek|consume|send|purge", "SQS")
    t.add_row("cw   log-groups|streams|tail|alarms|alarm-history", "CloudWatch")
    t.add_row("ctx [clear [service]]", "View / clear context")
    t.add_row("alias list | set <name> | rm <name>", "Manage aliases")
    t.add_row("config [set profile|region <val>]", "AWS config")
    console.print(t)


# ── Dispatch ──────────────────────────────────────────────────────────────────

_BUILTIN = {"ctx", "alias", "config", "help", "exit", "quit"}

# Known top-level service names in the Click app
_SERVICES = {"ecs", "s3", "lambda", "sqs", "cw"}

# Unambiguous command → service mapping.
# Commands listed here can be typed without the service prefix.
_IMPLICIT: dict[str, str] = {
    # ECS
    "clusters": "ecs", "services": "ecs", "tasks": "ecs",
    "scale": "ecs", "restart": "ecs", "stop": "ecs", "events": "ecs", "exec": "ecs",
    # S3
    "buckets": "s3", "ls": "s3", "cd": "s3",
    "get": "s3", "put": "s3", "presign": "s3", "rm": "s3", "cat": "s3",
    # Lambda
    "functions": "lambda", "invoke": "lambda", "env": "lambda",
    # SQS
    "queues": "sqs", "peek": "sqs", "consume": "sqs",
    "send": "sqs", "purge": "sqs", "redrive": "sqs",
    # CloudWatch
    "log-groups": "cw", "streams": "cw", "tail": "cw",
    "alarms": "cw", "alarm-history": "cw",
}

# Commands that exist in multiple services — resolved by active context.
# Order determines priority when more than one service has context set.
_AMBIGUOUS: dict[str, list[str]] = {
    "info": ["ecs", "lambda", "sqs"],
    "logs": ["ecs", "lambda"],
}

# State keys that indicate a service has active context
_SERVICE_CONTEXT_KEY: dict[str, str] = {
    "ecs":    "context.ecs.cluster_arn",
    "lambda": "context.lambda.function_name",
    "sqs":    "context.sqs.queue_url",
    "s3":     "context.s3.bucket",
    "cw":     "context.cloudwatch.log_group",
}


def _resolve_implicit(ctx: AppContext, cmd: str) -> str | None:
    """Return the service prefix for an implicit command, or None if ambiguous/unknown."""
    if cmd in _IMPLICIT:
        return _IMPLICIT[cmd]
    if cmd in _AMBIGUOUS:
        for svc in _AMBIGUOUS[cmd]:
            if ctx.state.get(_SERVICE_CONTEXT_KEY.get(svc, "")):
                return svc
        # No context set for any candidate — tell the caller it's ambiguous
        return None
    return None


def _dispatch(ctx: AppContext, click_root, tokens: list[str]):
    """Route a parsed token list to either a built-in or a Click sub-command."""
    if not tokens:
        return

    head = tokens[0]

    if head == "help":
        _print_help()
        return
    if head == "ctx":
        _cmd_ctx(ctx, tokens[1:])
        return
    if head == "alias":
        _cmd_alias(ctx, tokens[1:])
        return
    if head == "config":
        _cmd_config(ctx, tokens[1:])
        return

    # If the first token isn't a known service, try implicit resolution
    if head not in _SERVICES and head not in _BUILTIN:
        svc = _resolve_implicit(ctx, head)
        if svc is None and head in _AMBIGUOUS:
            from rich.console import Console
            candidates = " or ".join(f"'{s} {head}'" for s in _AMBIGUOUS[head])
            Console().print(f"[yellow]Ambiguous:[/yellow] use {candidates}")
            return
        if svc is not None:
            tokens = [svc] + tokens

    # Track which service is now active (built-ins don't change it)
    if tokens[0] in _SERVICES:
        ctx.active_service = tokens[0]

    # Delegate to Click
    try:
        click_root.main(tokens, standalone_mode=False, prog_name="awsomecli")
    except SystemExit:
        pass
    except Exception as exc:
        from rich.console import Console
        Console().print(f"[red]Error:[/red] {exc}")


# ── Main REPL loop ────────────────────────────────────────────────────────────

def run_repl(ctx: AppContext, click_root):
    history_file = Path.home() / ".awsomecli" / "history"
    history_file.parent.mkdir(parents=True, exist_ok=True)

    session: PromptSession = PromptSession(
        history=FileHistory(str(history_file)),
        auto_suggest=AutoSuggestFromHistory(),
        completer=NestedCompleter.from_nested_dict(_COMPLETIONS),
        style=_STYLE,
        complete_while_typing=True,
    )

    from rich.console import Console
    Console().print(
        "[bold cyan]awsomecli[/bold cyan]  "
        "[dim]type [bold]help[/bold] for commands, [bold]exit[/bold] to quit[/dim]"
    )

    while True:
        try:
            line = session.prompt(lambda: _build_prompt(ctx), style=_STYLE)
        except KeyboardInterrupt:
            continue
        except EOFError:
            break

        line = line.strip()
        if not line:
            continue
        if line in ("exit", "quit"):
            break

        try:
            tokens = shlex.split(line)
        except ValueError as exc:
            from rich.console import Console
            Console().print(f"[red]Parse error:[/red] {exc}")
            continue

        _dispatch(ctx, click_root, tokens)
