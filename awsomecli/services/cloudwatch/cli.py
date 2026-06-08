import typer

from awsomecli.context import get_ctx
from awsomecli.resolver import resolve_cw_alarm, resolve_cw_log_group
from awsomecli.services.cloudwatch import api
from awsomecli.ui.display import console, print_kv, print_success, print_table

app = typer.Typer(help="Amazon CloudWatch — logs, alarms")


@app.command(name="log-groups")
def log_groups(pick: bool = typer.Option(False, "--pick", "-p")):
    """List log groups and set the active one."""
    ctx = get_ctx()
    lg = resolve_cw_log_group(ctx, force=pick)
    print_success(f"Active log group: [bold]{lg}[/bold]")


@app.command()
def streams():
    """List log streams in the active log group."""
    ctx = get_ctx()
    lg = resolve_cw_log_group(ctx)
    stream_list = api.list_log_streams(ctx, lg)
    print_table(
        f"Streams: {lg}",
        stream_list,
        columns=[("logStreamName", "Stream"), ("lastEventTimestamp", "Last Event")],
        empty_msg="No streams found.",
    )


@app.command()
def tail(
    follow: bool = typer.Option(False, "--follow", "-f"),
    filter_pattern: str = typer.Option("", "--filter", help="CloudWatch filter pattern"),
    since: int = typer.Option(60, "--since", help="Minutes of history"),
):
    """Tail the active log group."""
    ctx = get_ctx()
    lg = resolve_cw_log_group(ctx)
    from awsomecli.services.ecs.api import tail_cw_logs
    tail_cw_logs(ctx, log_group=lg, follow=follow, since_minutes=since)


@app.command()
def alarms(pick: bool = typer.Option(False, "--pick", "-p")):
    """List alarms and set the active one."""
    ctx = get_ctx()
    alarm_list = api.list_alarms(ctx)
    print_table(
        "CloudWatch Alarms",
        alarm_list,
        columns=[("AlarmName", "Name"), ("StateValue", "State"), ("MetricName", "Metric")],
        empty_msg="No alarms found.",
    )
    if alarm_list:
        resolve_cw_alarm(ctx, force=pick)


@app.command(name="alarm-history")
def alarm_history():
    """Show state change history for the active alarm."""
    ctx = get_ctx()
    alarm_name = resolve_cw_alarm(ctx)
    history = api.get_alarm_history(ctx, alarm_name)
    print_table(
        f"Alarm History: {alarm_name}",
        history,
        columns=[("Timestamp", "Time"), ("HistoryItemType", "Type"), ("HistorySummary", "Summary")],
        empty_msg="No history.",
    )
