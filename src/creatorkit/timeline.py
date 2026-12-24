from fractions import Fraction
from xml.etree import ElementTree as ET


def add(parent, tag, value):
    ET.SubElement(parent, tag).text = str(value)


def export(media, keep, target):
    fps = media.fps
    base = round(fps)
    if fps not in (base, Fraction(base * 1000, 1001)):
        raise ValueError("XML requires a standard constant frame rate")
    channels = media.audio["channels"]
    if channels > 2:
        raise ValueError("XML supports mono and stereo audio")

    def rate(parent):
        node = ET.SubElement(parent, "rate")
        add(node, "timebase", base)
        add(node, "ntsc", str(fps != base).upper())

    def describe(parent):
        if media.video:
            video = ET.SubElement(parent, "video")
            fmt = ET.SubElement(video, "format") if parent is tracks else video
            sample = ET.SubElement(fmt, "samplecharacteristics")
            rate(sample)
            for key in ("width", "height"):
                add(sample, key, media.video[key])
        audio = ET.SubElement(parent, "audio")
        fmt = ET.SubElement(audio, "format") if parent is tracks else audio
        sample = ET.SubElement(fmt, "samplecharacteristics")
        add(sample, "depth", media.audio.get("bits_per_sample") or 16)
        add(sample, "samplerate", media.audio["sample_rate"])
        if parent is not tracks:
            add(audio, "channelcount", channels)

    spans = [(round(a * fps), round(b * fps)) for a, b in keep]
    spans = [(a, b) for a, b in spans if b > a]
    if not spans:
        raise ValueError("No complete frames to export")
    root = ET.Element("xmeml", version="5")
    seq = ET.SubElement(root, "sequence", id="sequence-1")
    add(seq, "name", media.path.stem + " cut")
    add(seq, "duration", sum(b - a for a, b in spans))
    rate(seq)
    tracks = ET.SubElement(seq, "media")
    describe(tracks)
    streams = ([("video", 1)] if media.video else []) + [
        ("audio", i + 1) for i in range(channels)
    ]
    first = True
    for kind, index in streams:
        track = ET.SubElement(tracks.find(kind), "track")
        cursor = 0
        for n, (a, b) in enumerate(spans, 1):
            clip = ET.SubElement(track, "clipitem", id=f"{kind}-{index}-{n}")
            add(clip, "name", media.path.name)
            add(clip, "duration", round(media.duration * fps))
            rate(clip)
            for key, value in zip(
                ("start", "end", "in", "out"),
                (cursor, cursor + b - a, a, b),
                strict=True,
            ):
                add(clip, key, value)
            cursor += b - a
            file = ET.SubElement(clip, "file", id="file-1")
            if first:
                add(file, "name", media.path.name)
                add(file, "pathurl", media.path.as_uri())
                rate(file)
                add(file, "duration", round(media.duration * fps))
                describe(ET.SubElement(file, "media"))
                first = False
            source = ET.SubElement(clip, "sourcetrack")
            add(source, "mediatype", kind)
            add(source, "trackindex", index)
            for typ, num in streams:
                link = ET.SubElement(clip, "link")
                add(link, "linkclipref", f"{typ}-{num}-{n}")
                add(link, "mediatype", typ)
                add(link, "trackindex", num)
                add(link, "clipindex", n)
    ET.indent(root)
    target.write_bytes(
        b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n'
        + ET.tostring(root, encoding="utf-8")
    )
