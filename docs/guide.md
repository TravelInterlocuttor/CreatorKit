# CreatorKit editing guide

[Install CreatorKit](../README.md#install-from-source) · [Report an issue](https://github.com/TravelInterlocuttor/CreatorKit/issues/new/choose)

## Try a three-second recording

Run these commands in a scratch directory with your virtual environment active.
The first command generates a test tone with a pause in the middle. Turn down
your headphones before listening.

```sh
ffmpeg -f lavfi -i "sine=frequency=440:sample_rate=48000:duration=3" -af "volume=0:enable='between(t,1,1.99)'" demo.wav
creatorkit demo.wav
creatorkit demo.wav --render --xml
```

The preview should show one cut near 1–2 seconds. Exact boundaries depend
on the audio blocks FFmpeg processes. On FFmpeg 9.0.2 the summary was
`demo.wav | 1 cut | estimated savings 1.003s of 3.000s`.

Open `creatorkit-output/demo.wav.cut.wav` to hear about two seconds of tone.
The XML beside it describes two retained clips referencing `demo.wav`.
Keep the source file available if you move the timeline to an editor.

## Choose a threshold for dialogue

1. Pick a take with quiet speech, room tone and a long pause.
2. Run `creatorkit take.mov --threshold -40 --minimum 0.8`.
3. Check the reported start and end times against the **original** take.
   If a cut reaches into speech, try −45 dB. If a quiet room still registers
   as sound, try −35 dB. Change one setting at a time.
4. To keep natural breaks, increase the minimum to 1.2 seconds. A qualifying
   pause is removed in full. This setting does not leave 1.2 seconds behind.
5. Export with the same options. Listen across each join before publishing.

```sh
creatorkit take.mov --threshold -40 --minimum 0.8 --render --xml -o review
```

For manual adjustments, [import the XML](../README.md#premiere-pro-workflow-experimental).
The MP4 is a separate flattened edit. Premiere import is experimental.

## Command reference

`creatorkit SOURCE [OPTIONS]` takes one file or one directory. Quote paths
containing spaces. Preview is the default and writes nothing.

| Option | Effect |
| --- | --- |
| `--threshold DB` | Level at or below 0 dB. Default −35. |
| `--minimum SECONDS` | Shortest qualifying silence. Default 0.5, minimum 0.001. |
| `--preview` | Show cuts only. Cannot be combined with export flags. |
| `--render` | Encode the retained segments to MP4 or WAV. |
| `--xml` | Write an editable XMEML sequence per source. |
| `-o DIR`, `--output DIR` | Create the destination directory if needed. |
| `--help` | Display the installed CLI's options. |

## Batch runs and recovery

Preview the directory first. Use a separate destination for each pass so
previous renders never become part of the next batch.

```sh
creatorkit "Day 1" --minimum 1
creatorkit "Day 1" --minimum 1 --render -o "Edits/Day 1"
```

A successful run exits with 0. A processing failure exits with 1 after
the remaining files have been attempted. Invalid command arguments exit
with 2. Retry failed files individually to avoid existing output conflicts.

| Symptom | What to check |
| --- | --- |
| Missing executable | Run `ffmpeg -version` and `ffprobe -version` in the same terminal. Reopen it after installing FFmpeg. |
| Unknown encoder libx264 | Install an FFmpeg build with libx264 enabled. |
| No audio stream | Check the source using `ffprobe -hide_banner take.mov`. Video without audio cannot be analyzed. |
| No cuts | Check for music on the first audio track, then try a less negative threshold. |
| Entire file is silent | Check the selected recording and lower the threshold. No empty render is created. |
| XML rejects the rate or channel count | Use constant-frame-rate footage and mono or stereo audio. Try `--render` alone if you only need a rough cut. |
| Media offline after XML import | Relink to the original recording. The XML stores an absolute path. |

Before reporting a problem, remove personal paths from logs and XML. Include
your command, OS, Python and FFmpeg versions, and the expected cut times.
