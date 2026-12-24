import json
import re
import subprocess
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory


@dataclass
class Media:
    path: Path
    duration: float
    audio: dict
    video: dict | None
    fps: Fraction


def run(*args, log=False):
    result = subprocess.run(
        args, check=False, capture_output=True, encoding="utf-8", errors="replace"
    )
    if result.returncode:
        raise ValueError(result.stderr.strip()[-900:] or f"{args[0]} failed")
    return result.stderr if log else result.stdout


def probe(path):
    data = json.loads(
        run(
            "ffprobe",
            "-protocol_whitelist",
            "file",
            "-v",
            "error",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            path,
        )
    )
    streams = data.get("streams", [])
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    video = next(
        (
            s
            for s in streams
            if s["codec_type"] == "video"
            and not s.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    if not audio:
        raise ValueError("No audio stream found")
    duration = float(data.get("format", {}).get("duration", 0))
    if duration <= 0:
        raise ValueError("Unknown media duration")
    try:
        fps = Fraction(video["avg_frame_rate"]) if video else Fraction(30)
    except (ZeroDivisionError, KeyError, ValueError):
        raise ValueError("Unknown frame rate") from None
    if fps <= 0:
        raise ValueError("Invalid frame rate")
    return Media(path, duration, audio, video, fps)


def intervals(log, duration):
    start = None
    for kind, value in re.findall(r"silence_(start|end):\s*([-+\d.eE]+)", log):
        time = min(duration, max(0, float(value)))
        if kind == "start":
            start = time
        elif start is not None:
            if time > start:
                yield start, time
            start = None
    if start is not None and start < duration:
        yield start, duration


def detect(media, threshold, minimum):
    log = run(
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-nostats",
        "-protocol_whitelist",
        "file",
        "-i",
        media.path,
        "-map",
        "0:a:0",
        "-af",
        f"silencedetect=noise={threshold}dB:d={minimum:.6f}",
        "-f",
        "null",
        "-",
        log=True,
    )
    return list(intervals(log, media.duration))


def complement(cuts, duration):
    cursor = 0
    for start, end in cuts:
        if start > cursor:
            yield cursor, start
        cursor = max(cursor, end)
    if cursor < duration:
        yield cursor, duration


def render(media, keep, target):
    filters = []
    inputs = []
    for i, (start, end) in enumerate(keep):
        span = f"start={start:.9f}:end={end:.9f}"
        if media.video:
            filters.append(
                f"[0:{media.video['index']}]trim={span},setpts=PTS-STARTPTS[v{i}]"
            )
            inputs.append(f"[v{i}]")
        filters.append(f"[0:a:0]atrim={span},asetpts=PTS-STARTPTS[a{i}]")
        inputs.append(f"[a{i}]")
    video = bool(media.video)
    labels = "[v][a]" if video else "[a]"
    filters.append(
        "".join(inputs) + f"concat=n={len(keep)}:v={int(video)}:a=1" + labels
    )
    options = (
        [
            "-map",
            "[v]",
            "-map",
            "[a]",
            "-c:v",
            "libx264",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
        ]
        if video
        else ["-map", "[a]", "-c:a", "pcm_s16le"]
    )
    with TemporaryDirectory() as folder:
        script = Path(folder) / "graph.txt"
        script.write_text(";\n".join(filters), encoding="ascii")
        command = (
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-n",
            "-protocol_whitelist",
            "file",
            "-i",
            media.path,
        )
        try:
            run(*command, "-/filter_complex", script, *options, target)
        except ValueError as exc:
            if "Unrecognized option" not in str(exc):
                raise
            run(*command, "-filter_complex_script", script, *options, target)
