"""
Root CLI entry point.
- No args + TTY  →  interactive REPL
- Args provided  →  single-shot command execution (good for scripting)
"""
import sys

import typer
from typer.main import get_command

from awsomecli.context import get_ctx
from awsomecli.services.ecs.cli import app as ecs_app
from awsomecli.services.s3.cli import app as s3_app
from awsomecli.services.lambda_.cli import app as lambda_app
from awsomecli.services.sqs.cli import app as sqs_app
from awsomecli.services.cloudwatch.cli import app as cw_app

app = typer.Typer(
    name="awsomecli",
    help="A snazzy, stateful AWS CLI. Run bare to enter the REPL.",
    invoke_without_command=True,
    no_args_is_help=False,
)

app.add_typer(ecs_app, name="ecs")
app.add_typer(s3_app, name="s3")
app.add_typer(lambda_app, name="lambda")
app.add_typer(sqs_app, name="sqs")
app.add_typer(cw_app, name="cw")

config_app = typer.Typer(help="Configure AWS profile and region.")
app.add_typer(config_app, name="config")


@config_app.command("set")
def config_set(
    key: str = typer.Argument(..., help="profile or region"),
    value: str = typer.Argument(...),
):
    """Set AWS profile or region (persisted to state)."""
    from rich.console import Console
    ctx = get_ctx()
    console = Console()
    if key == "profile":
        ctx.state.profile = value
        ctx.invalidate_clients()
        console.print(f"[green]✓[/green] Profile → [bold]{value}[/bold]")
    elif key == "region":
        ctx.state.region = value
        ctx.invalidate_clients()
        console.print(f"[green]✓[/green] Region → [bold]{value}[/bold]")
    else:
        console.print(f"[red]Unknown key:[/red] {key}  (use 'profile' or 'region')")


@config_app.command("show")
def config_show():
    """Show current AWS profile and region."""
    from rich.console import Console
    ctx = get_ctx()
    Console().print(
        f"Profile: [bold]{ctx.state.profile}[/bold]  "
        f"Region:  [bold]{ctx.state.region}[/bold]"
    )

_in_repl = False


@app.callback()
def _root(typer_ctx: typer.Context):
    global _in_repl
    # Ensure the global AppContext is initialised exactly once.
    _ = get_ctx()

    if typer_ctx.invoked_subcommand is None and not _in_repl:
        if sys.stdin.isatty():
            _in_repl = True
            from awsomecli.repl import run_repl
            click_root = get_command(app)
            run_repl(get_ctx(), click_root)
            _in_repl = False
        else:
            # Non-TTY with no subcommand: just show help
            typer_ctx.get_help()


def main():
    app()
