import typer

from awsomecli.context import get_ctx
from awsomecli.resolver import resolve_sqs_queue
from awsomecli.services.sqs import api
from awsomecli.ui.confirm import confirm_destructive
from awsomecli.ui.display import console, print_kv, print_success, print_table

app = typer.Typer(help="Amazon SQS — queues, messages")


@app.command()
def queues(pick: bool = typer.Option(False, "--pick", "-p")):
    """List queues and set the active one."""
    ctx = get_ctx()
    url = resolve_sqs_queue(ctx, force=pick)
    display = ctx.aliases.display(url)
    print_success(f"Active queue: [bold]{display}[/bold]")


@app.command()
def info():
    """Show attributes of the active queue."""
    ctx = get_ctx()
    url = resolve_sqs_queue(ctx)
    attrs = api.get_queue_attributes(ctx, url)
    print_kv(
        ctx.aliases.display(url),
        {
            "Messages Available": attrs.get("ApproximateNumberOfMessages", "—"),
            "Messages In Flight": attrs.get("ApproximateNumberOfMessagesNotVisible", "—"),
            "Visibility Timeout": attrs.get("VisibilityTimeout", "—"),
            "Message Retention (s)": attrs.get("MessageRetentionPeriod", "—"),
            "DLQ": attrs.get("RedrivePolicy", "—"),
        },
    )


@app.command()
def peek(count: int = typer.Option(5, "--count", "-n", help="Number of messages to peek")):
    """Peek at messages without deleting them."""
    ctx = get_ctx()
    url = resolve_sqs_queue(ctx)
    messages = api.receive_messages(ctx, url, count=count, delete=False)
    for i, msg in enumerate(messages, 1):
        console.print(f"\n[bold cyan]── Message {i} ──[/bold cyan]")
        console.print(msg.get("Body", ""))
    if not messages:
        console.print("[dim]No messages available.[/dim]")


@app.command()
def consume(count: int = typer.Option(1, "--count", "-n")):
    """Receive and delete messages."""
    ctx = get_ctx()
    url = resolve_sqs_queue(ctx)
    messages = api.receive_messages(ctx, url, count=count, delete=True)
    console.print(f"Consumed [bold]{len(messages)}[/bold] message(s).")
    for msg in messages:
        console.print(msg.get("Body", ""))


@app.command()
def send(body: str = typer.Option(..., "--body", "-b", help="Message body (JSON string)")):
    """Send a message to the active queue."""
    ctx = get_ctx()
    url = resolve_sqs_queue(ctx)
    api.send_message(ctx, url, body)
    print_success("Message sent.")


@app.command()
def purge():
    """Purge all messages from the active queue."""
    ctx = get_ctx()
    url = resolve_sqs_queue(ctx)
    display = ctx.aliases.display(url)
    if confirm_destructive(f"purge all messages from '{display}'"):
        api.purge_queue(ctx, url)
        print_success(f"Queue [bold]{display}[/bold] purged.")
