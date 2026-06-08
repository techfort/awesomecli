from __future__ import annotations
from typing import TYPE_CHECKING

from awsomecli.aws.paginate import paginate

if TYPE_CHECKING:
    from awsomecli.context import AppContext


def list_functions(ctx: AppContext) -> list[dict]:
    return paginate(ctx.client("lambda"), "list_functions", "Functions")


def get_function(ctx: AppContext, name: str) -> dict:
    return ctx.client("lambda").get_function(FunctionName=name)["Configuration"]


def invoke_function(ctx: AppContext, name: str, payload: str) -> dict:
    import json
    resp = ctx.client("lambda").invoke(
        FunctionName=name,
        Payload=payload.encode(),
        LogType="Tail",
    )
    body = resp["Payload"].read().decode()
    return {"StatusCode": resp["StatusCode"], "Body": body}
