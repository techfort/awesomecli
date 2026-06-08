"""Thin boto3 wrappers for ECS. All functions take AppContext as first arg."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from awsomecli.aws.paginate import paginate

if TYPE_CHECKING:
    from awsomecli.context import AppContext


def list_clusters(ctx: AppContext) -> list[dict]:
    client = ctx.client("ecs")
    arns = paginate(client, "list_clusters", "clusterArns")
    if not arns:
        return []
    return client.describe_clusters(clusters=arns, include=["TAGS"])["clusters"]


def list_services(ctx: AppContext, cluster_arn: str) -> list[dict]:
    client = ctx.client("ecs")
    arns = paginate(client, "list_services", "serviceArns", cluster=cluster_arn)
    if not arns:
        return []
    services = []
    for i in range(0, len(arns), 10):
        batch = arns[i : i + 10]
        services.extend(
            client.describe_services(cluster=cluster_arn, services=batch)["services"]
        )
    return services


def list_tasks(
    ctx: AppContext, cluster_arn: str, service_name: str | None = None
) -> list[dict]:
    client = ctx.client("ecs")
    kwargs: dict = {"cluster": cluster_arn}
    if service_name:
        kwargs["serviceName"] = service_name
    arns = paginate(client, "list_tasks", "taskArns", **kwargs)
    if not arns:
        return []
    tasks = client.describe_tasks(cluster=cluster_arn, tasks=arns)["tasks"]
    for task in tasks:
        short_id = task["taskArn"].split("/")[-1]
        started = task.get("startedAt")
        started_str = (
            started.astimezone(timezone.utc).strftime("%H:%M UTC") if started else "—"
        )
        task["_display"] = f"{short_id[:12]}  {task.get('lastStatus', '?')}  {started_str}"
    return tasks


def get_service(ctx: AppContext, cluster_arn: str, service_name: str) -> dict:
    client = ctx.client("ecs")
    return client.describe_services(cluster=cluster_arn, services=[service_name])[
        "services"
    ][0]


def scale_service(
    ctx: AppContext, cluster_arn: str, service_name: str, desired_count: int
):
    ctx.client("ecs").update_service(
        cluster=cluster_arn, service=service_name, desiredCount=desired_count
    )


def restart_service(ctx: AppContext, cluster_arn: str, service_name: str):
    ctx.client("ecs").update_service(
        cluster=cluster_arn, service=service_name, forceNewDeployment=True
    )


def stop_task(ctx: AppContext, cluster_arn: str, task_arn: str):
    ctx.client("ecs").stop_task(
        cluster=cluster_arn, task=task_arn, reason="Stopped via awsomecli"
    )


def get_task_log_configs(ctx: AppContext, cluster_arn: str, task_arn: str) -> list[dict]:
    """Return [{container, log_group, stream_prefix}] from the task definition."""
    client = ctx.client("ecs")
    task = client.describe_tasks(cluster=cluster_arn, tasks=[task_arn])["tasks"][0]
    td = client.describe_task_definition(taskDefinition=task["taskDefinitionArn"])[
        "taskDefinition"
    ]
    configs = []
    for c in td["containerDefinitions"]:
        lc = c.get("logConfiguration", {})
        if lc.get("logDriver") == "awslogs":
            opts = lc.get("options", {})
            configs.append(
                {
                    "container": c["name"],
                    "log_group": opts.get("awslogs-group"),
                    "stream_prefix": opts.get("awslogs-stream-prefix"),
                }
            )
    return configs


def tail_cw_logs(
    ctx: AppContext,
    log_group: str,
    stream_prefix: str | None = None,
    follow: bool = False,
    since_minutes: int = 60,
):
    """Stream CloudWatch log events to stdout."""
    from rich.console import Console
    console = Console()

    client = ctx.client("logs")
    start_ms = int((time.time() - since_minutes * 60) * 1000)
    kwargs: dict = {"logGroupName": log_group, "startTime": start_ms, "interleaved": True}
    if stream_prefix:
        kwargs["logStreamNamePrefix"] = stream_prefix

    next_token = None
    last_event_ts = start_ms

    while True:
        if next_token:
            kwargs["nextToken"] = next_token

        resp = client.filter_log_events(**kwargs)
        events = resp.get("events", [])

        for ev in events:
            ts = datetime.fromtimestamp(ev["timestamp"] / 1000, tz=timezone.utc)
            ts_str = ts.strftime("%H:%M:%S")
            msg = ev["message"].rstrip()
            console.print(f"[dim]{ts_str}[/dim]  {msg}", highlight=False)
            last_event_ts = ev["timestamp"]

        next_token = resp.get("nextToken")

        if not follow:
            if not next_token:
                break
        else:
            if not events:
                time.sleep(1)
                kwargs.pop("nextToken", None)
                kwargs["startTime"] = last_event_ts + 1
                next_token = None
