"""Safe table rendering helpers for column visibility controls."""

from html import escape
from typing import Iterable, Mapping, Sequence


SENSITIVE_COLUMNS = frozenset({"email", "token", "secret", "api_key", "password", "phone"})


def allowed_columns(
    columns: Sequence[str],
    visible_columns: Iterable[str],
    authorized_columns: Iterable[str] | None = None,
) -> list[str]:
    """Return columns that may be rendered into markup.

    Hidden columns are omitted entirely instead of being rendered with CSS such as
    display:none. Sensitive fields additionally require explicit authorization.
    """
    visible = set(visible_columns)
    authorized = set(authorized_columns or ())
    safe_columns: list[str] = []

    for column in columns:
        if column not in visible:
            continue
        if column in SENSITIVE_COLUMNS and column not in authorized:
            continue
        safe_columns.append(column)

    return safe_columns


def render_table_rows(
    rows: Sequence[Mapping[str, object]],
    columns: Sequence[str],
    visible_columns: Iterable[str],
    authorized_columns: Iterable[str] | None = None,
) -> str:
    """Render table body HTML using only visible and authorized fields."""
    safe_columns = allowed_columns(columns, visible_columns, authorized_columns)
    rendered_rows: list[str] = []

    for row in rows:
        cells = "".join(
            f'<td data-column="{escape(column)}">{escape(str(row.get(column, "")))}</td>'
            for column in safe_columns
        )
        rendered_rows.append(f"<tr>{cells}</tr>")

    return "".join(rendered_rows)
