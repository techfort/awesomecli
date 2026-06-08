"""
Context resolvers: each resolve_* function ensures the named entity is in state,
prompting the user (and optionally aliasing) if it isn't.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from awsomecli.ui.select import pick_one, prompt_alias

if TYPE_CHECKING:
    from awsomecli.context import AppContext


# ── ECS ──────────────────────────────────────────────────────────────────────

def resolve_ecs_cluster(ctx: AppContext, force: bool = False) -> str:
    arn = ctx.state.get("context.ecs.cluster_arn")
    if arn and not force:
        return arn

    from awsomecli.services.ecs.api import list_clusters
    clusters = list_clusters(ctx)

    chosen = pick_one("ECS Cluster", clusters, display_key="clusterName")
    arn = chosen["clusterArn"]

    alias = prompt_alias(chosen["clusterName"])
    if alias:
        ctx.aliases.register(arn, alias)

    ctx.state.set("context.ecs.cluster_arn", arn)
    ctx.state.set("context.ecs.cluster_name", chosen["clusterName"])
    return arn


def resolve_ecs_service(ctx: AppContext, force: bool = False) -> str:
    cluster_arn = resolve_ecs_cluster(ctx)

    name = ctx.state.get("context.ecs.service_name")
    arn  = ctx.state.get("context.ecs.service_arn")
    if name and arn and not force:
        return name

    from awsomecli.services.ecs.api import list_services
    services = list_services(ctx, cluster_arn)

    chosen = pick_one("ECS Service", services, display_key="serviceName")
    name = chosen["serviceName"]

    alias = prompt_alias(name)
    if alias:
        ctx.aliases.register(chosen["serviceArn"], alias)
        ctx.aliases.register(name, alias)  # also by name for prompt display

    ctx.state.set("context.ecs.service_arn", chosen["serviceArn"])
    ctx.state.set("context.ecs.service_name", name)
    return name


def resolve_ecs_task(ctx: AppContext, force: bool = False) -> str:
    cluster_arn = resolve_ecs_cluster(ctx)

    task_arn = ctx.state.get("context.ecs.task_arn")
    if task_arn and not force:
        return task_arn

    service_name = ctx.state.get("context.ecs.service_name")

    from awsomecli.services.ecs.api import list_tasks
    tasks = list_tasks(ctx, cluster_arn, service_name)

    chosen = pick_one("ECS Task", tasks, display_key="_display")
    task_arn = chosen["taskArn"]

    ctx.state.set("context.ecs.task_arn", task_arn)
    return task_arn


# ── S3 ───────────────────────────────────────────────────────────────────────

def resolve_s3_bucket(ctx: AppContext, force: bool = False) -> str:
    bucket = ctx.state.get("context.s3.bucket")
    if bucket and not force:
        return bucket

    from awsomecli.services.s3.api import list_buckets
    buckets = list_buckets(ctx)

    chosen = pick_one("S3 Bucket", buckets, display_key="Name")
    bucket = chosen["Name"]

    alias = prompt_alias(bucket)
    if alias:
        ctx.aliases.register(bucket, alias)

    ctx.state.set("context.s3.bucket", bucket)
    ctx.state.set("context.s3.prefix", "")
    return bucket


# ── Lambda ───────────────────────────────────────────────────────────────────

def resolve_lambda_function(ctx: AppContext, force: bool = False) -> str:
    name = ctx.state.get("context.lambda.function_name")
    if name and not force:
        return name

    from awsomecli.services.lambda_.api import list_functions
    functions = list_functions(ctx)

    chosen = pick_one("Lambda Function", functions, display_key="FunctionName")
    name = chosen["FunctionName"]

    alias = prompt_alias(name)
    if alias:
        ctx.aliases.register(chosen["FunctionArn"], alias)

    ctx.state.set("context.lambda.function_name", name)
    return name


# ── SQS ──────────────────────────────────────────────────────────────────────

def resolve_sqs_queue(ctx: AppContext, force: bool = False) -> str:
    url = ctx.state.get("context.sqs.queue_url")
    if url and not force:
        return url

    from awsomecli.services.sqs.api import list_queues
    queues = list_queues(ctx)

    chosen = pick_one("SQS Queue", queues, display_key="_name")
    url = chosen["QueueUrl"]

    alias = prompt_alias(chosen["_name"])
    if alias:
        ctx.aliases.register(url, alias)

    ctx.state.set("context.sqs.queue_url", url)
    return url


# ── CloudWatch ────────────────────────────────────────────────────────────────

def resolve_cw_log_group(ctx: AppContext, force: bool = False) -> str:
    lg = ctx.state.get("context.cloudwatch.log_group")
    if lg and not force:
        return lg

    from awsomecli.services.cloudwatch.api import list_log_groups
    groups = list_log_groups(ctx)

    chosen = pick_one("Log Group", groups, display_key="logGroupName")
    lg = chosen["logGroupName"]

    ctx.state.set("context.cloudwatch.log_group", lg)
    ctx.state.set("context.cloudwatch.log_stream", None)
    return lg


def resolve_cw_alarm(ctx: AppContext, force: bool = False) -> str:
    name = ctx.state.get("context.cloudwatch.alarm_name")
    if name and not force:
        return name

    from awsomecli.services.cloudwatch.api import list_alarms
    alarms = list_alarms(ctx)

    chosen = pick_one("Alarm", alarms, display_key="AlarmName")
    name = chosen["AlarmName"]

    ctx.state.set("context.cloudwatch.alarm_name", name)
    return name
