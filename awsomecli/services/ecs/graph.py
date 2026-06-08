from dataclasses import dataclass


@dataclass
class EntityNode:
    name: str
    label: str
    requires: list[str]
    list_fn: str
    id_key: str
    display_key: str
    commands: list[str]
    children: list[str]


GRAPH: dict[str, EntityNode] = {
    "cluster": EntityNode(
        name="cluster",
        label="ECS Cluster",
        requires=[],
        list_fn="list_clusters",
        id_key="clusterArn",
        display_key="clusterName",
        commands=["info"],
        children=["service", "task"],
    ),
    "service": EntityNode(
        name="service",
        label="ECS Service",
        requires=["cluster"],
        list_fn="list_services",
        id_key="serviceArn",
        display_key="serviceName",
        commands=["info", "scale", "restart", "events", "logs"],
        children=["task"],
    ),
    "task": EntityNode(
        name="task",
        label="ECS Task",
        requires=["cluster"],
        list_fn="list_tasks",
        id_key="taskArn",
        display_key="_display",
        commands=["info", "stop", "logs"],
        children=["container"],
    ),
    "container": EntityNode(
        name="container",
        label="ECS Container",
        requires=["cluster", "task"],
        list_fn="list_containers",
        id_key="name",
        display_key="name",
        commands=["exec", "logs"],
        children=[],
    ),
}
