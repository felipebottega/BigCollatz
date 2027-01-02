"""File naming shared by the search and summary commands."""

from pathlib import Path


def report_path(source: Path, settings: dict, *, summary: bool = False) -> Path:
    fields = ("max_odd_steps", "cases_per_level", "depth", "seed")
    suffix = "_" + "_".join(str(int(settings[key])) for key in fields)
    stem = source.stem.removesuffix(suffix)
    marker = ".summary" if summary else ""
    return source.with_name(f"{stem}{marker}{suffix}.json")
