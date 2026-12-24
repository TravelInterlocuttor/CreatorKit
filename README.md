# CreatorKit

![CreatorKit — Cut silence. Keep the original.](docs/creatorkit.png)

[Editing guide](docs/guide.md) · [Test runs](https://github.com/TravelInterlocuttor/CreatorKit/actions/workflows/tests.yml) · [Contributing](CONTRIBUTING.md)

Find long pauses in a recording, review the proposed cuts and make a shorter
rough cut or an editable timeline. CreatorKit runs locally using FFmpeg.
No accounts, API keys, uploads or network calls are needed during processing.

## Install from source

Use Python 3.11 or newer and an FFmpeg build with ffprobe, libx264 and AAC.
Install FFmpeg with your package manager and open a fresh terminal.

| Platform | Command |
| --- | --- |
| macOS with Homebrew | `brew install ffmpeg` |
| Debian or Ubuntu | `sudo apt update && sudo apt install ffmpeg` |
| Windows with winget | `winget install Gyan.FFmpeg` |

Check that both `ffmpeg -version` and `ffprobe -version` work. Get the source from GitHub and enter the project directory.

```sh
git clone https://github.com/TravelInterlocuttor/CreatorKit.git
cd CreatorKit
```

Alternatively, [download the source ZIP](https://github.com/TravelInterlocuttor/CreatorKit/archive/refs/heads/main.zip), extract it and open the directory containing `pyproject.toml` in your terminal.

**macOS and Linux**

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
creatorkit --help
```

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install .
creatorkit --help
```

Activate the environment again in new terminals. If PowerShell blocks
activation, run `.\.venv\Scripts\python.exe -m pip install .` and use
`.\.venv\Scripts\creatorkit.exe` for the commands below.

## Edit a recording

Preview first. The table shows each proposed removal in seconds on the
original timeline, followed by the estimated total savings.

```sh
creatorkit "Interview 01.mov"
creatorkit "Interview 01.mov" --preview --threshold -40 --minimum 0.8
```

By default, FFmpeg looks for at least 0.5 seconds of audio below −35 dB
across all channels of the first audio stream. Use a more negative threshold
to protect quiet speech. Raise the threshold toward zero if room noise masks
pauses. Increase the minimum to preserve short breaths. This measures signal
level and cannot distinguish music, noise and speech.

Repeat the chosen settings when exporting. Combine both flags for an MP4
and a timeline, or use either flag alone.

```sh
creatorkit "Interview 01.mov" --threshold -40 --minimum 0.8 --render --xml
creatorkit podcast.wav --render -o edits
creatorkit recordings --xml -o timelines
```

- **Video** produces H.264/AAC MP4. **Audio** produces 16-bit PCM WAV.
  Rendering re-encodes even when no silence is found. Cuts are hard edits.
- **Output** defaults to a `creatorkit-output` folder beside the input files.
  For example, `Interview 01.mov.cut.mp4` and `Interview 01.mov.cut.xml`
  retain the source extension to avoid name collisions. Existing exports
  cause an error. Choose another directory with `-o` for another pass.
- **Batch** processes one directory level in filename order, independently
  per file. It recognizes MP4, MOV, MKV, AVI, WebM, M4V, MP3, WAV, AAC,
  FLAC, M4A, OGG and Opus. A single path can use any format FFmpeg reads.
  Failed files are reported and processing continues. Exit status is nonzero
  if any failed. Entirely silent files yield no export.
- **Scope** is ordinary recordings with aligned streams and even video
  dimensions. Only the first video and audio streams are edited. Subtitles,
  additional tracks and source timecode are omitted. Many cuts can consume
  substantial memory. Review joins for clipped syllables and timing drift.

## Premiere Pro workflow (experimental)

Import the generated Final Cut Pro 7 interchange XML (xmeml version 5) via
File → Import. Keep the originals in place. Each retained segment references
the original file using an absolute file URI. Relink if moving machines.
Avoid sharing XML publicly without reviewing the paths it contains.

Use constant-frame-rate video with integer or standard 1000/1001 rates and
mono or stereo audio. Audio-only sequences use a 30 fps editing grid. XML
rounds boundaries to frames, so savings and encoded durations can differ
slightly. Variable-frame-rate footage can drift.

**Premiere Pro import has not been verified.** Automated tests inspect XML
structure, source URIs, links, frame rates and edit boundaries. Before relying
on a timeline, check media relinking, audio channels, sync and the first and
last cuts in your Premiere version.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) to run the synthetic media tests.
Report problems through [GitHub Issues](https://github.com/TravelInterlocuttor/CreatorKit/issues).

CreatorKit is [MIT licensed](LICENSE). FFmpeg is installed separately.
