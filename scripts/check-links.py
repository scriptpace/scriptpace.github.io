#!/usr/bin/env python3
"""Check internal HTML links and local asset references."""

from __future__ import annotations

import html.parser
import sys
from pathlib import Path
from urllib.parse import urlparse


SITE_ORIGIN = "https://scriptpace.github.io"
ROOT = Path(__file__).resolve().parents[1]


class LinkParser(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {k.lower(): (v or "") for k, v in attrs}
        if tag == "a" and values.get("href"):
            self.links.append(("href", values["href"]))
        if tag == "img" and values.get("src"):
            self.links.append(("src", values["src"]))
        if tag == "source" and values.get("srcset"):
            first = values["srcset"].split(",")[0].strip().split()[0]
            if first:
                self.links.append(("srcset", first))
        if tag == "meta":
            key = values.get("property") or values.get("name")
            if key in ("og:image", "twitter:image") and values.get("content"):
                self.links.append((key, values["content"]))


def resolve(source: Path, value: str) -> Path | None:
    if value.startswith(f"{SITE_ORIGIN}/"):
        value = value[len(SITE_ORIGIN):]
    parsed = urlparse(value)
    if parsed.scheme or parsed.netloc or value.startswith("#"):
        return None
    clean = parsed.path
    if not clean:
        return None
    if clean.startswith("/"):
        return ROOT / clean.lstrip("/")
    return (source.parent / clean).resolve()


def exists_with_exact_case(path: Path) -> bool:
    """Check each path component exactly, even on case-insensitive filesystems."""
    try:
        parts = path.relative_to(ROOT).parts
    except ValueError:
        return False
    current = ROOT
    for part in parts:
        if not current.is_dir():
            return False
        try:
            names = {entry.name for entry in current.iterdir()}
        except OSError:
            return False
        if part not in names:
            return False
        current = current / part
    return current.exists()


def main() -> int:
    errors: list[str] = []
    for source in sorted(ROOT.rglob("*.html")):
        parser = LinkParser()
        parser.feed(source.read_text(encoding="utf-8"))
        for kind, value in parser.links:
            target = resolve(source, value)
            if target is None:
                continue
            try:
                target.relative_to(ROOT)
            except ValueError:
                errors.append(f"{source.relative_to(ROOT)}: {kind} escapes site root: {value}")
                continue
            if not exists_with_exact_case(target):
                errors.append(f"{source.relative_to(ROOT)}: missing {kind} target: {value}")
                continue
            if target.is_dir():
                target = target / "index.html"
            if not exists_with_exact_case(target) or not target.is_file():
                errors.append(f"{source.relative_to(ROOT)}: missing {kind} target: {value}")
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("internal links and assets passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
