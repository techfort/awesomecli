import json
from typing import Optional

import typer

from awsomecli.context import get_ctx
from awsomecli.resolver import resolve_lambda_function
from awsomecli.services.lambda_ import api
from awsomecli.ui.display import console, print_kv, print_success, print_table

app = typer.Typer(help="AWS Lambda — functions, invocations, logs")


@app.command()
def functions(pick: bool = typer.Option(False, "--pick", "-p")):
    """List functions and set the active one."""
    ctx = get_ctx()
    name = resolve_lambda_function(ctx, force=pick)
    print_success(f"Active function: [bold]{name}[/bold]")


@app.command()
def info():
    """Show configuration for the active function."""
    ctx = get_ctx()
    name = resolve_lambda_function(ctx)
    cfg = api.get_function(ctx, name)
    print_kv(
        f"Function: {name}",
        {
            "Runtime": cfg.get("Runtime"),
            "Handler": cfg.get("Handler"),
            "Memory (MB)": cfg.get("MemorySize"),
            "Timeout (s)": cfg.get("Timeout"),
            "Last Modified": cfg.get("LastModified"),
            "State": cfg.get("State"),
        },
    )


@app.command()
def invoke(
    payload: str = typer.Option("{}", "--payload", help="JSON payload string"),
    file: Optional[str] = typer.Option(None, "--file", "-f", help="Path to JSON payload file"),
):
    """Invoke the active function."""
    ctx = get_ctx()
    name = resolve_lambda_function(ctx)

    if file:
        with open(file) as fh:
            payload = fh.read()

    result = api.invoke_function(ctx, name, payload)
    console.print(f"[bold]Status:[/bold] {result['StatusCode']}")
    try:
        parsed = json.loads(result["Body"])
        console.print_json(json.dumps(parsed))
    except Exception:
        console.print(result["Body"])


@app.command()
def logs(
    follow: bool = typer.Option(False, "--follow", "-f"),
    since: int = typer.Option(60, "--since", help="Minutes of history"),
):
    """Tail CloudWatch logs for the active function."""
    ctx = get_ctx()
    name = resolve_lambda_function(ctx)
    log_group = f"/aws/lambda/{name}"
    from awsomecli.services.ecs.api import tail_cw_logs
    tail_cw_logs(ctx, log_group=log_group, follow=follow, since_minutes=since)


@app.command()
def env():
    """Show environment variables for the active function."""
    ctx = get_ctx()
    name = resolve_lambda_function(ctx)
    cfg = api.get_function(ctx, name)
    env_vars = cfg.get("Environment", {}).get("Variables", {})
    print_table(
        f"Env: {name}",
        [{"Key": k, "Value": v} for k, v in sorted(env_vars.items())],
        columns=[("Key", "Key"), ("Value", "Value")],
        empty_msg="No environment variables.",
    )
