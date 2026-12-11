from __future__ import annotations

import re
import typing as t


# non-quoted identifier syntax, `$` excluded
# quoted identifiers accept almost anything
_IDENT_RE: t.Final[re.Pattern[str]] = re.compile(r"[a-zA-Z_][0-9a-zA-Z_]*")


def validate_ident(kind: str, name: str) -> None:
    if not _IDENT_RE.fullmatch(name):
        raise ValueError(f"non-compliant {kind}: {name!r}")
