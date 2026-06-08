from datetime import datetime, timezone

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

console = Console()

_STATUS_COLORS = {
    "RUNNING": "green",
    "ACTIVE": "green",
    "OK": "green",
    "STOPPED": "red",
    "INACTIVE": "red",
    "ALARM": "red",
    "PENDING": "yellow",
    "DRAINING": "yellow",
    "INSUFFICIENT_DATA": "yellow",
    "DEPROVISIONING": "yellow",
}


def colorize(value: str) -> str:
    color = _STATUS_COLORS.get(value.upper())
    return f"[{color}]{value}[/{color}]" if color else value


def fmt_time(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return str(value)


def print_table(
    title: str,
    rows: list[dict],
    columns: list[tuple[str, str]],
    empty_msg: str = "No results.",
):
    if not rows:
        console.print(f"[dim]{empty_msg}[/dim]")
        return

    table = Table(title=title, box=box.ROUNDED, highlight=False, show_lines=False)
    for _, col_label in columns:
        table.add_column(col_label)

    for row in rows:
        cells = []
        for col_key, _ in columns:
            val = row.get(col_key)
            if val is None:
                cells.append("[dim]—[/dim]")
            elif isinstance(val, datetime):
                cells.append(fmt_time(val))
            else:
                s = str(val)
                # Auto-colorize anything that looks like a status field
                upper = s.upper()
                if upper in _STATUS_COLORS:
                    cells.append(colorize(s))
                else:
                    cells.append(s)
        table.add_row(*cells)

    console.print(table)


def print_kv(title: str, data: dict):
    lines = []
    for k, v in data.items():
        if v is None:
            continue
        display = fmt_time(v) if isinstance(v, datetime) else str(v)
        lines.append(f"[bold cyan]{k}[/bold cyan]  {display}")
    console.print(Panel("\n".join(lines), title=title, expand=False, border_style="cyan"))


def print_success(msg: str):
    console.print(f"[green]✓[/green] {msg}")


def print_error(msg: str):
    console.print(f"[red]✗[/red] {msg}")


def print_warning(msg: str):
    console.print(f"[yellow]![/yellow] {msg}")
