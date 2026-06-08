import questionary
from rich.console import Console

console = Console(stderr=True)


def pick_one(label: str, items: list[dict], display_key: str) -> dict:
    """Interactively pick one item. Auto-selects if only one option."""
    if not items:
        raise ValueError(f"No {label}s found")

    if len(items) == 1:
        console.print(f"[dim]Only one {label} found — auto-selecting: {items[0][display_key]}[/dim]")
        return items[0]

    choices = [
        questionary.Choice(title=item[display_key], value=item)
        for item in items
    ]

    result = questionary.select(
        f"Select {label}:",
        choices=choices,
        use_shortcuts=False,
    ).ask()

    if result is None:
        raise KeyboardInterrupt(f"No {label} selected")

    return result


def prompt_alias(display_name: str) -> str | None:
    """Ask the user if they want to alias a resource. Returns alias or None."""
    result = questionary.text(
        f"Alias '{display_name}' as? (enter to skip):",
        default="",
    ).ask()
    return result.strip() or None
