import math
from pathlib import Path
from tempfile import TemporaryDirectory

import typer
from rich.console import Console
from rich.table import Table

from .media import complement, detect, probe, render
from .timeline import export

app = typer.Typer(add_completion=False, pretty_exceptions_enable=False)
console = Console(markup=False, highlight=False)
extensions = {
    ".mp4",
    ".mov",
    ".mkv",
    ".avi",
    ".webm",
    ".m4v",
    ".mp3",
    ".wav",
    ".aac",
    ".flac",
    ".m4a",
    ".ogg",
    ".opus",
}


@app.command()
def main(
    source: Path = typer.Argument(..., exists=True, resolve_path=True),
    threshold: float = typer.Option(-35.0, max=0, help="Silence threshold in dB."),
    minimum: float = typer.Option(0.5, min=0.001, help="Minimum silence in seconds."),
    render: bool = typer.Option(False, help="Write MP4 or WAV."),
    xml: bool = typer.Option(False, help="Write Final Cut Pro 7 XML."),
    output: Path | None = typer.Option(
        None, "--output", "-o", help="Output directory."
    ),
    preview: bool = typer.Option(False, help="Show cuts only (default)."),
):
    """Find silence in a file or directory. Preview unless an export is requested."""
    if preview and (render or xml):
        raise typer.BadParameter("Choose preview or export")
    if not all(map(math.isfinite, (threshold, minimum))):
        raise typer.BadParameter("Use finite numbers")
    directory = source if source.is_dir() else source.parent
    dest = output or directory / "creatorkit-output"
    files = (
        sorted(
            p
            for p in directory.iterdir()
            if p.is_file() and p.suffix.lower() in extensions
        )
        if source.is_dir()
        else [source]
    )
    if not files:
        raise typer.BadParameter("No supported media files found")
    failed = False
    for path in files:
        try:
            process(path, dest, threshold, minimum, render, xml)
        except (ValueError, OSError) as exc:
            console.print(f"{path.name} — {exc}", style="red")
            failed = True
    if failed:
        raise typer.Exit(1)


def process(path, dest, threshold, minimum, write_media, xml):
    media = probe(path)
    cuts = detect(media, threshold, minimum)
    table = Table("Start (s)", "End (s)", "Remove (s)", title=path.name)
    for a, b in cuts:
        table.add_row(*(f"{v:.3f}" for v in (a, b, b - a)))
    if cuts:
        console.print(table)
    saved = sum(b - a for a, b in cuts)
    console.print(
        f"{path.name} | {len(cuts)} cut{'s' if len(cuts) != 1 else ''} | estimated savings {saved:.3f}s of {media.duration:.3f}s"
    )
    if not (write_media or xml):
        return
    keep = list(complement(cuts, media.duration))
    if not keep:
        raise ValueError("Entire file is silent. Nothing to export.")
    dest.mkdir(parents=True, exist_ok=True)
    jobs = []
    if xml:
        jobs.append((export, ".xml"))
    if write_media:
        jobs.append((render, ".mp4" if media.video else ".wav"))
    with TemporaryDirectory(dir=dest) as folder:
        results = []
        for action, suffix in jobs:
            target = dest / (path.name + ".cut" + suffix)
            if target.exists():
                raise ValueError(
                    f"{target} already exists. Choose another output directory."
                )
            temp = Path(folder) / target.name
            action(media, keep, temp)
            results.append((temp, target))
        for temp, target in results:
            temp.rename(target)
            console.print(f"Wrote {target}", style="green")
