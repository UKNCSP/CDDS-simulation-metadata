#!/usr/bin/env python3
# (C) British Crown Copyright 2026, Met Office.
# Please see LICENSE.md for license details.
"""Update copyright statements in leading Python and Markdown comments.

The directory defaults to the current directory. Git and virtual-environment directories are skipped. Existing starting
years are preserved, and current or future end years are left unchanged.
"""

import argparse
import os
import re
from datetime import date
from pathlib import Path


COPYRIGHT = re.compile(
    r'\(C\) British Crown Copyright (?P<start>[0-9]{4})'
    r'(?:-(?P<end>[0-9]{4}))?(?=, Met Office\.)'
)
EXCLUDED_DIRECTORIES = {'.git', '.venv', 'venv', '__pycache__', 'site', '.mypy_cache', '.pytest_cache', '.ruff_cache'}


def arg_parser() -> argparse.Namespace:
    """Parse command-line arguments. The script can accept a specific directory to update. If this is not given, the
    current working directory is used as the default root.

    Returns
    -------
    args: argparse.Namespace
        Arguments from the command line.

    Raises
    ------
    FileNotFoundError
        If the directory given in the command line does not exist.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', nargs='?', default='.', type=Path, help='Directory to scan (default: .)')
    args = parser.parse_args()
    if not args.directory.is_dir():
        raise FileNotFoundError(f'Directory not found: {args.directory}')

    return args


def get_header(text: str, suffix: str) -> str:
    """Returns the leading comment block (header) of .py and .md files while preserving whitespace and offsets.

    Parameters
    ----------
    text : str
        The file content.
    suffix : str
        The file extension e.g. .py or .md.

    Returns
    -------
    str
        The leading comment block (header).
    """
    if suffix == '.md':
        if not text.lstrip().startswith('<!--'):
            return ''
        return text.partition('-->')[0]

    header_lines = []
    for line in text.splitlines(keepends=True):
        if line.strip() and not line.lstrip().startswith('#'):
            break
        header_lines.append(line)
    return ''.join(header_lines)


def update_header(text: str, suffix: str, year: int) -> str:
    """Update the outdated copyright year in the header, leaving the rest of the file unchanged.

    Parameters
    ----------
    text : str
        The file content.
    suffix : str
        The file extension.
    year : int
        The year to update the copyright statement to.

    Returns
    -------
    str
        The updated file content.
    """
    header = get_header(text, suffix)
    match = COPYRIGHT.search(header)
    if match is None:
        return text

    start_year = match.group('start')
    end_year = int(match.group('end') or start_year)
    if end_year >= year:
        return text

    replacement = f'(C) British Crown Copyright {start_year}-{year}'

    return text[:match.start()] + replacement + text[match.end():]


def raise_walk_error(error: OSError) -> None:
    """Make traversal errors visible instead of silently skipping directories.

    Parameters
    ----------
    error : OSError
        The error encountered.

    Raises
    ------
    OSError
        If an error is encountered.
    """
    raise error


def update_file_header(path: Path, year: int) -> None:
    """Update a file only if needed, preserving its original content and newlines.

    Parameters
    ----------
    path : Path
        The file to update.
    year : int
        The year to update to.
    """
    # surrogateescape allows non-UTF-8 bytes to survive decoding and encoding.
    original_text = path.read_bytes().decode('utf-8', errors='surrogateescape')
    updated_text = update_header(original_text, path.suffix, year)
    if updated_text == original_text:
        return

    path.write_bytes(updated_text.encode('utf-8', errors='surrogateescape'))


def main() -> None:
    """Find eligible files and update their copyright headers using the current year."""
    args = arg_parser()
    year = date.today().year

    try:
        for directory, subdirectories, filenames in os.walk(args.directory, onerror=raise_walk_error):
            # os.walk uses this same list to decide which directories to visit.
            subdirectories[:] = [name for name in subdirectories if name not in EXCLUDED_DIRECTORIES]

            for file in filenames:
                path = Path(directory) / file
                if path.suffix not in {'.py', '.md'} or path.is_symlink() or not path.is_file():
                    continue
                update_file_header(path, year)

    except OSError as error:
        raise SystemExit(f'Copyright update failed: {error}') from error


if __name__ == '__main__':
    main()
