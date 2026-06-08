import subprocess
from typing import Optional

import typer

from awsomecli.context import get_ctx
from awsomecli.resolver import resolve_ecs_cluster, resolve_ecs_service, resolve_ecs_task
from awsomecli.services.ecs import api
from awsomecli.ui.confirm import confirm_destructive
from awsomecli.ui.display import (
    console, print_kv, print_success, print_table, print_warning,
)
from awsomecli.ui.select import pick_one

app = typer.Typer(help="Amazon ECS — clusters, services, tasks, containers")


@app.command()
def clusters(
    pick: bool = typer.Option(False, "--pick", "-p", help="Force re-select"),
):
    """List clusters and set the active one."""
    ctx = get_ctx()
    arn = resolve_ecs_cluster(ctx, force=pick)
    display = ctx.aliases.display(arn)
    print_success(f"Active cluster: [bold]{display}[/bold]")


@app.command()
def services(
    pick: bool = typer.Option(False, "--pick", "-p", help="Force re-select"),
):
    """List services in the active cluster and set the active one."""
    ctx = get_ctx()
    resolve_ecs_service(ctx, force=pick)
    name = ctx.state.get("context.ecs.service_name")
    print_success(f"Active service: [bold]{name}[/bold]")


@app.command()
def tasks():
    """List running tasks in the active cluster/service."""
    ctx = get_ctx()
    cluster_arn = resolve_ecs_cluster(ctx)
    service_name = ctx.state.get("context.ecs.service_name")
    task_list = api.list_tasks(ctx, cluster_arn, service_name)

    print_table(
        "ECS Tasks",
        task_list,
        columns=[
            ("_display", "Task / Status / Started"),
            ("cpu", "CPU"),
            ("memory", "Memory"),
        ],
        empty_msg="No running tasks found.",
    )


@app.command()
def info():
    """Show details for the active service."""
    ctx = get_ctx()
    cluster_arn = resolve_ecs_cluster(ctx)
    service_name = resolve_ecs_service(ctx)
    svc = api.get_service(ctx, cluster_arn, service_name)

    print_kv(
        f"Service: {service_name}",
        {
            "Status": svc.get("status", "—"),
            "Desired": str(svc.get("desiredCount", "—")),
            "Running": str(svc.get("runningCount", "—")),
            "Pending": str(svc.get("pendingCount", "—")),
            "Task Definition": svc.get("taskDefinition", "").split("/")[-1],
            "Launch Type": svc.get("launchType", "—"),
            "Created": svc.get("createdAt"),
        },
    )


@app.command()
def events():
    """Show recent deployment events for the active service."""
    ctx = get_ctx()
    cluster_arn = resolve_ecs_cluster(ctx)
    service_name = resolve_ecs_service(ctx)
    svc = api.get_service(ctx, cluster_arn, service_name)

    recent = svc.get("events", [])[:20]
    print_table(
        f"Events: {service_name}",
        [{"time": e.get("createdAt"), "message": e.get("message", "")} for e in recent],
        columns=[("time", "Time"), ("message", "Message")],
        empty_msg="No events.",
    )


@app.command()
def scale(
    count: int = typer.Argument(..., help="Desired task count"),
):
    """Scale the active service to N tasks."""
    ctx = get_ctx()
    cluster_arn = resolve_ecs_cluster(ctx)
    service_name = resolve_ecs_service(ctx)
    api.scale_service(ctx, cluster_arn, service_name, count)
    print_success(f"Scaled [bold]{service_name}[/bold] → {count} tasks")


@app.command()
def restart():
    """Force a new deployment of the active service."""
    ctx = get_ctx()
    cluster_arn = resolve_ecs_cluster(ctx)
    service_name = resolve_ecs_service(ctx)
    if confirm_destructive(f"restart service '{service_name}'"):
        api.restart_service(ctx, cluster_arn, service_name)
        print_success(f"New deployment triggered for [bold]{service_name}[/bold]")


@app.command()
def stop():
    """Stop the active (or selected) task."""
    ctx = get_ctx()
    cluster_arn = resolve_ecs_cluster(ctx)
    task_arn = resolve_ecs_task(ctx)
    short = task_arn.split("/")[-1][:12]
    if confirm_destructive(f"stop task {short}"):
        api.stop_task(ctx, cluster_arn, task_arn)
        ctx.state.set("context.ecs.task_arn", None)
        print_success(f"Task [bold]{short}[/bold] stopped")


@app.command()
def logs(
    follow: bool = typer.Option(False, "--follow", "-f", help="Tail continuously"),
    since: int = typer.Option(60, "--since", help="Minutes of history to show"),
    pick: bool = typer.Option(False, "--pick", "-p", help="Force re-select task"),
):
    """Stream CloudWatch logs for the active service or task."""
    ctx = get_ctx()
    cluster_arn = resolve_ecs_cluster(ctx)

    # Prefer task-level logs if a task is selected; fall back to service aggregate
    task_arn = ctx.state.get("context.ecs.task_arn")
    if task_arn and not pick:
        configs = api.get_task_log_configs(ctx, cluster_arn, task_arn)
    else:
        service_name = resolve_ecs_service(ctx)
        task_arn = resolve_ecs_task(ctx, force=pick)
        configs = api.get_task_log_configs(ctx, cluster_arn, task_arn)

    if not configs:
        print_warning("No awslogs configuration found for this task.")
        return

    if len(configs) > 1:
        chosen = pick_one(
            "Container",
            configs,
            display_key="container",
        )
    else:
        chosen = configs[0]

    api.tail_cw_logs(
        ctx,
        log_group=chosen["log_group"],
        stream_prefix=chosen.get("stream_prefix"),
        follow=follow,
        since_minutes=since,
    )


@app.command(name="exec")
def exec_(
    command: str = typer.Option("/bin/sh", "--command", "-c", help="Command to run"),
    container: Optional[str] = typer.Option(None, "--container", help="Container name"),
    pick: bool = typer.Option(False, "--pick", "-p", help="Force re-select task"),
):
    """Open an interactive shell in a running container via ECS Exec."""
    ctx = get_ctx()
    cluster_arn = resolve_ecs_cluster(ctx)
    task_arn = resolve_ecs_task(ctx, force=pick)

    cmd = [
        "aws", "ecs", "execute-command",
        "--cluster", cluster_arn,
        "--task", task_arn,
        "--interactive",
        "--command", command,
    ]
    if container:
        cmd += ["--container", container]
    if ctx.state.profile and ctx.state.profile != "default":
        cmd += ["--profile", ctx.state.profile]
    if ctx.state.region:
        cmd += ["--region", ctx.state.region]

    console.print(f"[dim]$ {' '.join(cmd)}[/dim]")
    subprocess.run(cmd)
