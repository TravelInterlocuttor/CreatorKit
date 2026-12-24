import shutil
from xml.etree import ElementTree as ET

import pytest
from typer.testing import CliRunner

from creatorkit.cli import app
from creatorkit.media import complement, detect, intervals, probe, run


def invoke(path, *args, code=0):
    result = CliRunner().invoke(app, [str(path), *args])
    assert result.exit_code == code, (result.output, result.exception)
    return result.output


@pytest.fixture
def audio(tmp_path):
    path = tmp_path / "voice.wav"
    run(
        "ffmpeg",
        "-v",
        "error",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=440:sample_rate=48000:duration=3",
        "-af",
        "volume=0:enable='between(t,1,1.99)'",
        "-ac",
        "2",
        path,
    )
    return path


def test_preview(audio):
    assert "1 cut" in invoke(audio, "--preview")
    assert "0 cuts" in invoke(audio, "--minimum", "1.5")
    assert "3.000s of" in invoke(audio, "--threshold", "-5")
    assert not (audio.parent / "creatorkit-output").exists()
    invoke(audio, "--render", "--threshold", "-5", code=1)


def test_batch(audio):
    shutil.copy(audio, audio.with_name("more.wav"))
    (audio.parent / "broken.mp4").write_bytes(b"bad")
    out = audio.parent / "edited"
    invoke(audio.parent, "--render", "--xml", "-o", str(out), code=1)
    assert len(list(out.glob("*.xml"))) == 2
    assert len(list(out.glob("*.wav"))) == 2
    for path in out.glob("*.wav"):
        assert probe(path).duration == pytest.approx(2, abs=0.04)
    assert "already exists" in invoke(audio, "--render", "-o", str(out), code=1)


@pytest.mark.parametrize("rate", ["30", "30000/1001"])
def test_video(audio, rate):
    source = audio.with_name("A & B.mov")
    run(
        "ffmpeg",
        "-v",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"testsrc2=size=160x90:rate={rate}:duration=3",
        "-i",
        audio,
        "-c:v",
        "libx264",
        "-c:a",
        "pcm_s16le",
        source,
    )
    [(start, end)] = detect(probe(source), -35, 0.5)
    assert (start, end) == pytest.approx((1, 2), abs=0.025)
    invoke(source, "--render", "--xml")
    folder = audio.parent / "creatorkit-output"
    edited = probe(next(folder.glob("*.mp4")))
    assert edited.video["codec_name"] == "h264"
    assert edited.audio["codec_name"] == "aac"
    assert edited.duration == pytest.approx(2, abs=0.09)
    assert not detect(edited, -35, 0.1)
    root = ET.parse(next(folder.glob("*.xml"))).getroot()
    assert root.tag == "xmeml" and root.get("version") == "5"
    assert root.findtext(".//pathurl") == source.resolve().as_uri()
    assert root.findtext("sequence/rate/ntsc") == ("TRUE" if "/" in rate else "FALSE")
    tracks = root.findall("./sequence/media/*/track")
    assert len(tracks) == 3
    for track in tracks:
        clips = track.findall("clipitem")
        assert [
            tuple(int(c.findtext(k)) for k in ("start", "end", "in", "out"))
            for c in clips
        ] == [(0, 30, 0, 30), (30, 60, 60, 90)]
    ids = {c.get("id") for c in root.iter("clipitem")}
    assert len(ids) == 6
    assert all(link.text in ids for link in root.iter("linkclipref"))


def test_edges():
    cuts = list(intervals("silence_start: 0 silence_end: 1 silence_start: 2", 3))
    assert list(complement(cuts, 3)) == [(1, 2)]
