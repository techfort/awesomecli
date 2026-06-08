import typer
from awsomecli.context import get_ctx
from awsomecli.resolver import resolve_s3_bucket
from awsomecli.services.s3 import api
from awsomecli.ui.display import console, print_success, print_table

app = typer.Typer(help="Amazon S3 — buckets, objects")


@app.command()
def buckets(pick: bool = typer.Option(False, "--pick", "-p")):
    """List buckets and set the active one."""
    ctx = get_ctx()
    bucket = resolve_s3_bucket(ctx, force=pick)
    print_success(f"Active bucket: [bold]{bucket}[/bold]")


@app.command()
def ls(prefix: str = typer.Argument("", help="Prefix to list (defaults to current)")):
    """List objects at the current prefix."""
    ctx = get_ctx()
    bucket = resolve_s3_bucket(ctx)
    current_prefix = prefix or ctx.state.get("context.s3.prefix", "")
    objects = api.list_objects(ctx, bucket, current_prefix)
    print_table(
        f"s3://{bucket}/{current_prefix}",
        objects,
        columns=[("Key", "Key"), ("_type", "Type"), ("Size", "Size"), ("LastModified", "Modified")],
        empty_msg="No objects found.",
    )


@app.command()
def cd(prefix: str = typer.Argument(..., help="Prefix to navigate into")):
    """Navigate into a prefix (updates context)."""
    ctx = get_ctx()
    resolve_s3_bucket(ctx)
    if prefix and not prefix.endswith("/"):
        prefix += "/"
    ctx.state.set("context.s3.prefix", prefix)
    print_success(f"Prefix → [bold]{prefix or '/'}[/bold]")
