import questionary


def confirm_destructive(action: str) -> bool:
    """Prompt before a destructive operation. Returns True if confirmed."""
    return questionary.confirm(
        f"Are you sure you want to {action}?",
        default=False,
    ).ask() or False
