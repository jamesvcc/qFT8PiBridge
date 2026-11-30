"""Check text hygiene and prevent new Python formatting debt relative to a base."""

import argparse
import subprocess
import sys
from pathlib import Path

TEXT_SUFFIXES = {
    ".py",
    ".sh",
    ".js",
    ".mjs",
    ".css",
    ".html",
    ".md",
    ".yml",
    ".yaml",
    ".toml",
    ".json",
    ".service",
    ".svg",
}
TEXT_NAMES = {"AGENTS.md", "VERSION", ".editorconfig", ".gitignore", ".gitattributes"}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args])


def format_errors(data: bytes, filename: str) -> bool:
    result = subprocess.run(
        ["ruff", "format", "--check", "--stdin-filename", filename, "-"],
        input=data,
        capture_output=True,
        check=False,
    )
    if result.returncode not in (0, 1):
        raise RuntimeError(f"Ruff format failed for {filename}")
    return result.returncode == 1


def hygiene(data: bytes) -> set[str]:
    errors = set()
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        errors.add("invalid UTF-8")
    if b"\r" in data:
        errors.add("non-LF line endings")
    if data and not data.endswith(b"\n"):
        errors.add("missing final newline")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, help="Git revision for baseline comparison")
    base = parser.parse_args().base
    git("rev-parse", "--verify", base + "^{commit}")
    paths = git("diff", "--name-only", "--diff-filter=ACMR", "-z", base, "--").decode().split("\0")
    # Include new local files so the same command can be used before committing.
    paths += git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0")
    failures = []
    for name in sorted(set(filter(None, paths))):
        path = Path(name)
        if (
            path.is_symlink()
            or not path.is_file()
            or (path.suffix not in TEXT_SUFFIXES and path.name not in TEXT_NAMES)
        ):
            continue
        data = path.read_bytes()
        old = subprocess.run(["git", "show", f"{base}:{name}"], capture_output=True, check=False)
        previous = old.stdout if old.returncode == 0 else None
        for error in sorted(hygiene(data) - (hygiene(previous) if previous is not None else set())):
            failures.append(f"{name}: {error}")
        if path.suffix == ".py" and format_errors(data, name):
            if previous is None or not format_errors(previous, name):
                failures.append(f"{name}: new Python formatting violation; run ruff format")
    for failure in failures:
        print(failure, file=sys.stderr)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
