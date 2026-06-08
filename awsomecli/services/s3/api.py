from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from awsomecli.context import AppContext


def list_buckets(ctx: AppContext) -> list[dict]:
    return ctx.client("s3").list_buckets().get("Buckets", [])


def list_objects(ctx: AppContext, bucket: str, prefix: str = "") -> list[dict]:
    client = ctx.client("s3")
    kwargs: dict = {"Bucket": bucket, "Delimiter": "/"}
    if prefix:
        kwargs["Prefix"] = prefix

    results = []
    paginator = client.get_paginator("list_objects_v2")
    for page in paginator.paginate(**kwargs):
        for cp in page.get("CommonPrefixes", []):
            results.append({"Key": cp["Prefix"], "_type": "prefix"})
        for obj in page.get("Contents", []):
            obj["_type"] = "object"
            results.append(obj)
    return results
