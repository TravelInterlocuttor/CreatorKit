# Contributing to CreatorKit

Install FFmpeg and activate a Python environment as described in the README.
From your fork, create a branch and run these commands at the repository root.

    python -m pip install -e . pytest ruff
    python -m pytest -q
    ruff check src tests
    ruff format --check src tests

Keep changes focused. Include a regression test for bug fixes, generate test
media with FFmpeg and update examples when CLI behavior changes. Describe the
OS, Python and FFmpeg versions you tested in your pull request. For XML
changes, report any Premiere import checks separately from automated tests.

Remove personal paths from logs and XML before sharing. Only share media
you have permission to publish. Contributions use the MIT license.
