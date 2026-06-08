from __future__ import annotations
from typing import TYPE_CHECKING

from awsomecli.aws.paginate import paginate

if TYPE_CHECKING:
    from awsomecli.context import AppContext


def list_queues(ctx: AppContext) -> list[dict]:
    urls = paginate(ctx.client("sqs"), "list_queues", "QueueUrls")
    return [{"QueueUrl": u, "_name": u.rstrip("/").split("/")[-1]} for u in urls]


def get_queue_attributes(ctx: AppContext, queue_url: str) -> dict:
    resp = ctx.client("sqs").get_queue_attributes(
        QueueUrl=queue_url, AttributeNames=["All"]
    )
    return resp.get("Attributes", {})


def receive_messages(ctx: AppContext, queue_url: str, count: int = 5, delete: bool = False) -> list[dict]:
    resp = ctx.client("sqs").receive_message(
        QueueUrl=queue_url,
        MaxNumberOfMessages=min(count, 10),
        AttributeNames=["All"],
        MessageAttributeNames=["All"],
        VisibilityTimeout=0 if not delete else 30,
    )
    messages = resp.get("Messages", [])
    if delete:
        for msg in messages:
            ctx.client("sqs").delete_message(
                QueueUrl=queue_url, ReceiptHandle=msg["ReceiptHandle"]
            )
    return messages


def send_message(ctx: AppContext, queue_url: str, body: str):
    ctx.client("sqs").send_message(QueueUrl=queue_url, MessageBody=body)


def purge_queue(ctx: AppContext, queue_url: str):
    ctx.client("sqs").purge_queue(QueueUrl=queue_url)
