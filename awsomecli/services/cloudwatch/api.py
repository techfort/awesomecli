from __future__ import annotations
from typing import TYPE_CHECKING

from awsomecli.aws.paginate import paginate

if TYPE_CHECKING:
    from awsomecli.context import AppContext


def list_log_groups(ctx: AppContext, prefix: str = "") -> list[dict]:
    kwargs = {}
    if prefix:
        kwargs["logGroupNamePrefix"] = prefix
    return paginate(ctx.client("logs"), "describe_log_groups", "logGroups", **kwargs)


def list_log_streams(ctx: AppContext, log_group: str) -> list[dict]:
    return paginate(
        ctx.client("logs"),
        "describe_log_streams",
        "logStreams",
        logGroupName=log_group,
        orderBy="LastEventTime",
        descending=True,
    )


def list_alarms(ctx: AppContext) -> list[dict]:
    return paginate(ctx.client("cloudwatch"), "describe_alarms", "MetricAlarms")


def get_alarm_history(ctx: AppContext, alarm_name: str) -> list[dict]:
    return paginate(
        ctx.client("cloudwatch"),
        "describe_alarm_history",
        "AlarmHistoryItems",
        AlarmName=alarm_name,
    )
