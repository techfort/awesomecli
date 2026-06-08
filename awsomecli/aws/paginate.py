def paginate(client, method: str, result_key: str, **kwargs) -> list:
    """Exhaust a boto3 paginator and return all results under result_key."""
    try:
        paginator = client.get_paginator(method)
    except Exception:
        # Fall back for APIs that don't have a paginator for this method
        response = getattr(client, method)(**kwargs)
        return response.get(result_key, [])

    results = []
    for page in paginator.paginate(**kwargs):
        results.extend(page.get(result_key, []))
    return results
