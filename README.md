# Broadcast test cards

[![Broadcast signal checks on main](https://github.com/quincycodes/ffmpeg-broadcast-testcards/actions/workflows/check-all.yml/badge.svg?branch=main)](https://github.com/quincycodes/ffmpeg-broadcast-testcards/actions/workflows/check-all.yml?query=branch%3Amain) · [Download the latest release (ZIP)](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/latest/download/broadcast-testcards.zip)

Generate and check Full HD SDR, UHD SDR and native 10-bit UHD HDR HLG signals using a single Python command on macOS, Linux or Windows. All three profiles are progressive, 16:9, with square pixels and stereo audio at 48 kHz.

## Broadcast references and acceptance criteria

The project implements the specific EBU, SMPTE and ITU-R references below; it does not certify equipment, approve programme delivery or claim complete standards conformance. A PASS applies to the selected signal, measurement interval and checks listed by the command. For delivery acceptance, identify the measurement point (source file, decoded contribution feed or emission output) and use the receiving broadcaster’s specification.

| Signal | Reference | What the project verifies |
|---|---|---|
| A/V timing | [EBU R 037 (2007)](https://tech.ebu.ch/docs/r/r037.pdf) | In `sync` mode, a one-frame peak-white flash and simultaneous 1 kHz stereo burst mark the same event. The analyzer measures **audio onset minus video onset** on the recording’s presentation timeline: positive = audio late. |
| Audio alignment | [EBU R 068](https://tech.ebu.ch/publications/r068) | Select `ebu` for nominal −18 dBFS alignment. Since 1.6.0 the generator uses the R 068 ratio of 1:8 (−18.06 dBFS); signed 24-bit PCM extrema are −1048576 and +1048575 (Table 1). AAC transmission does not preserve exact PCM codes. The −20 dBFS option is a separate setting. Neither tone level nor the live sample-peak meters measure programme loudness or maximum true peak under [EBU R 128](https://tech.ebu.ch/publications/r128). |
| SDR bars | [SMPTE RP 219, Figure 2](https://pub.smpte.org/latest/rp219/Rp219-2002.pdf) | The SDR checker samples the seven main bars and the gray side fields against the FFmpeg reference. It does not test bar-edge rise/fall times or every requirement of RP 219. |
| UHD HLG bars | [ITU-R BT.2111-3](https://www.itu.int/rec/R-REC-BT.2111-3-202505-I/en) | The HLG source checker samples 10-bit patches and checks the ramp in signal code values. It does not measure a display’s light output. |

**Which timing limit applies?** With the sign convention above, R 037 recommends −5 to +15 ms at each production stage and −40 to +60 ms overall at an output intended for emission. The project’s recorded-sync report instead uses **zero tolerance on measured A/V offset** to test a deliberately coincident reference signal. The source target is **0 ms**. In a local 1080p25 MOV test the analyzer measured 0 ms; deliberately delaying both audio channels by 480 samples at 48 kHz produced +10 ms. That injected delay fails the project test but lies within the R 037 per-stage range. The report does not apply the emission limits automatically.

The Milan clock on the live card shows civil time, not [SMPTE ST 12-1 timecode](https://pub.smpte.org/pub/st12-1/st0012-1-2014.pdf) or a shared timing reference. Matching flashes and tones verifies relative timing, not genlock, absolute latency or SDI performance.

## Video samples

[![Live SDR test card with Milan clock, rotating ring, stereo indicators and sync sweep](assets/live-preview.jpg)](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.0.1/live-1080p25.mp4)

The samples show the live card at each supported frame rate, starting at 12:00:00 Milan time (CET). Watch the white sweep cross the yellow marks as the 1 kHz beep alternates between the right and left channels. Each MP4 uses H.264 BT.709 SDR video and 48 kHz AAC stereo audio.

**New in 1.7.0 — 50 Hz (PAL regions).** The 1080p50 and 2160p50 samples contain 500 progressive frames in 10 seconds. They use the current EBU R 068 source level (−18.06 dBFS before AAC encoding). The other samples come from v1.0.1 and use the earlier −18.00 dBFS source.

| Frame rate | Full HD (1920×1080) | 4K UHD (3840×2160) |
|---|---|---|
| 24 fps | [1080p24 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.0.1/live-1080p24.mp4) | [2160p24 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.0.1/live-2160p24.mp4) |
| 25 fps | [1080p25 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.0.1/live-1080p25.mp4) | [2160p25 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.0.1/live-2160p25.mp4) |
| 29.97 fps | [1080p29.97 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.0.1/live-1080p29.97.mp4) | [2160p29.97 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.0.1/live-2160p29.97.mp4) |
| 30 fps | [1080p30 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.0.1/live-1080p30.mp4) | [2160p30 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.0.1/live-2160p30.mp4) |
| 50 fps | [1080p50 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.7.0/live-1080p50.mp4) | [2160p50 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.7.0/live-2160p50.mp4) |
| 59.94 fps | [1080p59.94 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.0.1/live-1080p59.94.mp4) | [2160p59.94 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.0.1/live-2160p59.94.mp4) |
| 60 fps | [1080p60 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.0.1/live-1080p60.mp4) | [2160p60 MP4](https://github.com/quincycodes/ffmpeg-broadcast-testcards/releases/download/v1.0.1/live-2160p60.mp4) |

Integer-rate samples last 10 seconds. At 30000/1001 and 60000/1001 fps, the clips contain 300 and 600 complete frames respectively and last 10.01 seconds.

To preview the 50p cards with the same audio level, run either command from the project directory. Press **q** to close the preview.

```sh
python3 testcard.py fhd live 50 ebu
python3 testcard.py uhd live 50 ebu
```

## Recorded sync report (1.6.0)

From the project directory, create a new sync file and analyze it against the **expected** profile and rate:

```sh
python3 testcard.py export fhd sync qc-sync.mov --fps 25 --duration 4
python3 testcard.py report-sync fhd qc-sync.mov --fps 25 > qc-sync.json
```

A saved loopback capture can replace the MOV. The JSON compares raster, square pixels, 16:9 display aspect, progressive field order, limited range, nominal frame rate (±0.01 fps), color tags, sample rate and channel count, then measures flash/tone offset (0 ms tolerance). The signed offset with the greatest absolute value determines the timing result, before display rounding. Every matched pair on both channels must measure zero; the median is reported separately. The detector resolves tone onset in 48-sample (1 ms) blocks, so a measured zero is not proof of sample-exact or physical synchronization. Color tags are metadata, not decoded pixel measurements. See [A/V offset](#measure-audiovideo-offset-140) for the observation window and ambiguity of the repeating pattern.

| Overall result | Exit | Interpretation |
|---|---:|---|
| PASS | 0 | All reported checks passed. |
| FAIL | 1 | Analysis completed; at least one measured value is outside its expected range. |
| ERROR | 2 | Analysis could not complete. Inspect the error and any preceding checks; do not interpret a missing measurement as zero offset. |

Provenance records the report analyzer version, FFmpeg build and selected stream indices when available. A successful timing measurement includes the first and last video PTS, the audio interval and matched event counts per channel. This report is not a full-duration delivery or SDI conformance test.

## Recorded bars report (1.6.0)

Generate a new clean bars file first, or skip the export if you already have the recording:

```sh
python3 testcard.py export fhd bars barre.mov --fps 25 --duration 3
python3 testcard.py report-bars fhd barre.mov --fps 25
```

For other recordings select the expected profile and frame rate, for example `python3 testcard.py report-bars uhd-hlg bars.mxf --fps 25`. The JSON uses the same metadata checks and PASS/FAIL/ERROR exit codes as `report-sync`. Separately, it samples the centers of the seven main 75% bars in the first decoded frame. Each Y′, Cb and Cr check lists measured and expected 10-bit codes and the project tolerance (±4 codes); the evidence lists the sampled row and columns. SDR references are the FFmpeg 8-bit pattern values multiplied by four, not native SMPTE RP 219 10-bit targets (e.g. white Y′ 720 vs 721, yellow Y′ 672 vs 674). The JSON names the reference used. An explicit full-range tag fails. If the range is unknown (for example with older FFprobe and ProRes), provenance retains the missing tag: only the sampled bar codes or, for sync, the sampled black/white luma values are verified. No range metadata PASS is inferred. HLG uses the 75% HLG reference row.

A metadata pass cannot override a failed pixel check. This spot check does not evaluate every frame, the full pattern, programme loudness or tone content. Use `check-file bars` for waveform checks on project-format PCM exports. The 1.6.0 reports are not included in earlier releases.

## Measure audio/video offset (1.4.0)

Use a recording of the **sync** signal with at least three seconds of flashes and tone bursts, not a live card or continuous bars:

```sh
python3 testcard.py export fhd sync flash.mov --duration 4
python3 testcard.py av-offset flash.mov
python3 testcard.py loopback udp --save received-sync
python3 testcard.py av-offset received-sync/udp.mkv
```

The analyzer examines up to about five seconds from the first video and 48 kHz stereo audio streams. It detects single-frame white flashes on black and one-frame 1 kHz bursts independently, compares their presentation times, and reports the median offset in milliseconds and video frames. Positive means audio lags video; negative means audio leads. Since 1.6.0 it reports alignment only when all matched offsets measure zero; the released v1.5.0 CLI uses a ±2 ms median window. A nonzero measured delay is a valid result, not a command failure. Missing, ambiguous or inconsistent event pairs return a nonzero status.

Flashes repeat about once per second: this measures **relative phase**, assuming the actual offset is less than half the repeat period. A whole-period delay is indistinguishable from alignment. This does not measure end-to-end transport latency or physical display/speaker delay.

## Waveform and vectorscope (1.3.0)

Project releases follow Semantic Versioning (MAJOR.MINOR.PATCH). Scopes accept local limited-range FHD or UHD BT.709 SDR files and UHD 10-bit BT.2020 NCL HLG files. From the project directory:

```sh
python3 testcard.py export fhd bars bars.mov --duration 10
python3 testcard.py scopes bars.mov
python3 check_scopes.py
```

FFplay displays the first video stream without audio. Left: Y′ waveform (horizontal picture position, higher codes at the top). Right: Cb increases to the right, Cr upwards, neutral at the center. SDR plots use 8-bit signal codes, including for 10-bit SDR ProRes. HLG plots use 10-bit codes (0–1023, neutral chroma 512) without BT.709 color targets; they do not measure display brightness. Press **q** to close. FFplay needs the waveform and vectorscope filters. The headless check uses FFmpeg to render the same filters and compares the trace positions with seven known bars. Pass `uhd` or `uhd-hlg` to the check for the matching UHD profile.

### Monitor a live input

To see the traces of a received MPEG-TS stream (not a recording), start the receiver in one terminal and the generator in another:

```sh
# Receiver
python3 testcard.py scopes 'udp://127.0.0.1:5000' --profile fhd
# Sender (second terminal)
python3 testcard.py stream fhd bars 'udp://127.0.0.1:5000?pkt_size=1316' --duration 10
```

| Transport | Scope receiver | Sender destination |
|---|---|---|
| SRT (10-bit UHD HLG example) | `scopes 'srt://127.0.0.1:9000?mode=listener' --profile uhd-hlg` | `stream uhd-hlg bars 'srt://127.0.0.1:9000?mode=caller&pkt_size=1316'` |
| RTMP (local publisher) | `scopes 'rtmp://127.0.0.1:1935/live/test' --listen --profile fhd` | `stream fhd bars 'rtmp://127.0.0.1:1935/live/test'` |

Prefix table commands with `python3 testcard.py`. For an existing RTMP playback URL, omit `--listen`. For live inputs, FFplay opens the URL once and the operator selects the signal scale: `fhd` or `uhd` for BT.709 SDR, `uhd-hlg` for 10-bit HLG. This is not an automatic check of the stream's color tags or raster. Use FFplay with the corresponding input protocol enabled. Press **q** to stop monitoring; UDP does not signal end-of-stream when the sender stops.

## Streaming and local loopback

Version 1.2 streams the existing live, sync and bars signals. Run this end-to-end test from the project directory on macOS or Linux (on Windows use `py -3`):

```sh
python3 testcard.py loopback all --save received-signals
ffplay received-signals/srt.mkv
```

The test starts a receiver on 127.0.0.1 and a temporary port, sends the sync card over each protocol and analyzes about 3.6 seconds of received media. Each protocol prints PASS or FAIL. A failure returns a nonzero exit status. Use a new directory for each saved run, or omit `--save` for temporary captures. The saved files contain the received H.264 and AAC streams. No external server or streaming account is required for loopback.

```sh
python3 testcard.py loopback udp --fps 59.94
python3 testcard.py loopback srt --profile uhd-hlg --fps 25
python3 testcard.py stream fhd live 'srt://127.0.0.1:9000?mode=caller&pkt_size=1316' --fps 25
python3 testcard.py stream uhd bars 'udp://127.0.0.1:5000?pkt_size=1316' --fps 30
python3 testcard.py stream fhd sync 'rtmp://127.0.0.1:1935/live/test' --duration 10
```

For manual streaming, start your receiving application or RTMP ingest server first. Replace the example host, port and path with your destination. Stop an open-ended stream with Ctrl+C. The default alignment level is −18 dBFS; `--level 20` selects −20 dBFS. All seven project frame rates are available.

| Transport | Container and signal | Receiver |
|---|---|---|
| SRT | MPEG-TS, H.264 and AAC stereo; SDR or 10-bit HLG | SRT listener |
| UDP | MPEG-TS, H.264 and AAC stereo; SDR or 10-bit HLG | UDP input |
| RTMP / RTMPS output | FLV, H.264 8-bit SDR and AAC stereo | RTMP or TLS-enabled RTMPS ingest; the built-in loopback uses plain RTMP |

On macOS, if the active FFmpeg build reports “Protocol not found” for SRT, Homebrew provides an alternative build with libsrt. Select it for the current terminal session:

```sh
brew install ffmpeg-full
export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH"
```

Check `ffmpeg -protocols` for srt, udp and rtmp input/output support. The build needs libx264, AAC, the matching muxers/demuxers and libsrt for SRT. HLG requires 10-bit x264 encoding. Use a computer fast enough to encode the selected raster and frame rate in real time.

The loopback checks decoded black/white levels, one-frame flash cadence, video timestamps, raster, color tags, frame rate and stereo audio format. Using the received audio and video timestamps, it looks for a 1 kHz tone in the center of the flash on both channels (−18 dBFS ±2 dB after AAC decoding) and quiet intervals on either side. The test verifies local transport and relative timing; network path latency and display/speaker delay require separate measurements.

### Optional YouTube Live output (1.5.0)

For the 1080p30 SDR test card, use the RTMPS server URL and stream key from YouTube Studio. In zsh, from the project directory:

```zsh
read -r 'yt_server?YouTube RTMPS server URL: '
read -rs 'yt_key?Stream key (hidden): '; echo
python3 testcard.py stream fhd live "${yt_server%/}/${yt_key}" --fps 30 --youtube
unset yt_server yt_key
```

The optional preset uses H.264 High, 6800 kb/s video with x264 CBR filler, a one-second VBV buffer, a two-second GOP, two B-frames and one reference frame. Audio is AAC stereo at 128 kb/s; the project keeps its native 48 kHz. The bitrate is the recommendation shown by Studio for the tested stream, not a universal YouTube bitrate. Hidden input keeps the literal key out of shell history; the destination still appears in local process arguments and may appear in FFmpeg errors.

Without `--youtube`, the existing CRF settings remain unchanged. RTMPS requires a TLS-capable FFmpeg build. Run `python3 check_youtube.py` for a 125-second RTMP loopback test without YouTube credentials. See [Jan Ozer on bitrate control](https://streaminglearningcenter.com/encoding/how-to-choose-your-bitrate-control-technique.html) and [YouTube encoder settings](https://support.google.com/youtube/answer/2853702).

## Export MOV and MXF

File export and decoded-file checks support all three profiles, all seven frame rates and the `live`, `bars` and `sync` signals. From the extracted folder:

```sh
python3 testcard.py export fhd sync flash.mov --fps 25 --duration 10
python3 testcard.py check-file sync flash.mov
python3 testcard.py export uhd-hlg bars hlg-bars.mxf --fps 59.94 --duration 5
python3 testcard.py check-file bars hlg-bars.mxf
```

On Windows use `py -3` in place of `python3`. Both file commands default to the EBU alignment level (−18 dBFS peak). Pass `--level 20` to both commands for −20 dBFS. The destination directory must exist and support hard links. Export requires a new filename.

| Extension | Video encoding | Audio |
|---|---|---|
| `.mov` | Apple ProRes 422 (standard profile, FFmpeg `prores_ks`), progressive 10-bit 4:2:2 | One interleaved stereo track, L/R, 48 kHz, 24-bit PCM |
| `.mxf` | MXF OP1a, all-intra H.264 (10-bit 4:2:2 `libx264`, CRF 10) | One interleaved stereo track, L/R, 48 kHz, 24-bit PCM |

The file checker recognizes older nominal −18.00 dBFS exports and identifies their waveform as legacy rather than exact R 068 PCM. These are project export profiles. Check the recipient's delivery specification for codec, bit rate and audio track layout. Install an FFmpeg build with the encoder for the selected container. SDR uses BT.709 and HLG uses BT.2020 NCL / ARIB STD-B67. The requested duration is rounded to a whole video frame (minimum one). Exported live clocks start at Milan civil time and advance with video timestamps.

`check-file` expects a project-format signal beginning at frame zero. It checks stream format, color tags, video timestamps and the first three nominal seconds (or the available shorter interval). For sync it checks the observed flash sequence and both PCM waveforms sample by sample. For bars and live it samples the centers of the seven main bars in the first frame and checks the continuous or alternating tone. The picture tolerance is four 10-bit code values. A successful check exits with status zero. Full-duration analysis, arbitrary capture offsets and physical output measurements are outside this check.

## Requirements

- Python 3.9 or later. The program uses only the standard library.
- Matching FFmpeg, FFplay and FFprobe builds on PATH. The project targets FFmpeg 9.0.x. Playback requires FFplay with audio and video output. Automated checks run without a display or speakers.
- Enable the lavfi input device and the drawtext, drawbox, movie, rotate, loop, overlay, showvolume, smptehdbars, aevalsrc, scale, extractplanes, colorspace and lutyuv filters in the corresponding binaries.
- Extract the entire archive before running a command. Keep the graphs and assets folders next to testcard.py. The font and Milan time-zone data are included. HLG uses a private temporary directory with about 25 MB for its reference frame.

## Quick start

From the extracted folder on macOS or Linux:

```sh
python3 testcard.py fhd live 25
python3 testcard.py uhd check all
python3 testcard.py uhd-hlg live retina 60
```

On Windows, open PowerShell in the extracted folder:

```powershell
py -3 testcard.py fhd live 25
py -3 testcard.py uhd check all
py -3 testcard.py uhd-hlg live retina 60
```

Press **q** to close playback. Run the launcher with **--help** for syntax. To use the Mac command table with Python, replace each zsh launcher with its matching Python command above and keep the mode, frame rate and level arguments.

## Mac commands

| Mode | Full HD (1920×1080) | UHD (3840×2160) | UHD HDR HLG (3840×2160) | What to look for |
|---|---|---|---|---|
| Live card | `zsh testcard-fhd.zsh live 25 ebu` | `zsh testcard-uhd.zsh live 25 ebu` | `zsh testcard-uhd-hlg.zsh live 25 ebu` | The white sweep crosses the yellow marks as the active channel beeps. |
| Retina preview | `zsh testcard-fhd.zsh live retina 24 ebu` | `zsh testcard-uhd.zsh live retina 24 ebu` | `zsh testcard-uhd-hlg.zsh live retina 24 ebu` | Fullscreen Lanczos preview at 2560×1440 for a 2560×1600 MacBook panel. |
| Flash card | `zsh testcard-fhd.zsh sync 59.94` | `zsh testcard-uhd.zsh sync 59.94` | `zsh testcard-uhd-hlg.zsh sync 59.94` | One white frame on black with a simultaneous 1 kHz pulse on both channels. |
| Clean bars | `zsh testcard-fhd.zsh bars 25 ebu` | `zsh testcard-uhd.zsh bars 25 ebu` | `zsh testcard-uhd-hlg.zsh bars 25 ebu` | Unobstructed reference bars with a continuous stereo reference tone. |
| Single-rate check | `zsh testcard-fhd.zsh check 29.97` | `zsh testcard-uhd.zsh check 29.97` | `zsh testcard-uhd-hlg.zsh check 29.97` | Measured bar values and signal checks in Terminal. |
| All-rate check | `zsh testcard-fhd.zsh check all` | `zsh testcard-uhd.zsh check all` | `zsh testcard-uhd-hlg.zsh check all` | Results for each frame rate and a final pass/fail summary. |

## Frame rates and levels

All three profiles support **24, 25, 29.97, 30, 50, 59.94 and 60 fps**. The default is 25. The two fractional rates use 30000/1001 and 60000/1001. Beeps start on video frame boundaries every 30 or 60 frames at those rates (1.001 seconds), and every second at integer rates. The clock shows civil time in Milan, including CET/CEST. The sync events follow elapsed video time.

The optional final argument selects the digital peak level: `ebu` for −18 dBFS or `20` for −20 dBFS. Live defaults to −20 dBFS. Bars, sync and check default to −18 dBFS. FFplay starts at 30% listening volume.

## Reading the live card

- The light and dark ring is a visual design choice for this project. It turns clockwise once every four seconds so a frozen picture is easy to spot. The circle inside the square helps reveal stretching, and the edge marks help reveal cropping.
- The first 120 ms beep is on the right, the next on the left. The active channel box lights up as the sweep reaches the center.
- The two LED rows measure the generated stereo sample peaks in 20 ms windows. Green is below −12 dBFS, amber begins at −12 and red begins at −3.
- Use ordinary live mode on a native-resolution external monitor. Retina mode scales the preview to a fixed size, including when a different display is connected.

## Interpreting the checks

For each SDR frame rate the checker compares the 8-bit Y/Cb/Cr values of the seven main 75% bars and both gray side fields with the FFmpeg pattern reference. It checks flash placement, black and white luma (16 and 235), both audio waveforms, pulse duration and silence between pulses. At 25 fps the flash lasts 40 ms, or 1,920 samples per channel. At fractional rates the audio duration is rounded to the nearest sample.

A successful all-rate run ends with `Summary: 7 passed, 0 failed.` If one rate fails, the script continues with the remaining rates, reports failures and exits with status 1. These measurements cover the generated digital signal. Measuring display/speaker latency or an encoder/decoder chain requires a capture or measurement at that output.

The `ebu` audio profile uses the −18 dBFS alignment level specified in [EBU R 068](https://tech.ebu.ch/publications/r068). The reference to EBU R 037 applies specifically to `sync` mode, which pairs a one-frame white flash with a simultaneous 1 kHz tone of the same duration to check relative audio/video timing. [EBU R 037](https://tech.ebu.ch/publications/r037)

## UHD HDR HLG

Run the following commands from the project folder. Close each preview with **q**.

```zsh
zsh testcard-uhd-hlg.zsh check all
zsh testcard-uhd-hlg.zsh bars 59.94 ebu
zsh testcard-uhd-hlg.zsh sync 25 ebu
zsh testcard-uhd-hlg.zsh live retina 25 ebu
```

The source uses progressive 3840×2160, square pixels, planar little-endian 10-bit 4:2:0, BT.2020 primaries, the BT.2020 non-constant-luminance matrix and the ARIB STD-B67 (HLG) transfer characteristic. The clean pattern uses the HLG narrow-range geometry and nonlinear component values from Figure 1 and Tables 1, 2 and 5. It includes 100% and 75% bars, gray steps, a code-value ramp with footroom and headroom, near-black PLUGE fields and BT.709 color patches expressed in the HLG signal. [ITU-R BT.2111-3](https://www.itu.int/rec/R-REC-BT.2111)

Neutral black is Y′ 64, 75% HLG white is 721 and nominal peak white is 940, with Cb and Cr centered at 512. The live overlay uses 75% HLG as its graphics white for text, the ring and the LED scale. The full-field sync flash uses peak white (940) for one frame. These numbers specify signal codes. Display luminance depends on the receiver, its HLG mapping and viewing settings.

At each rate, `check` verifies the generated raster, pixel format, frame rate and color tags, samples both rows of color bars and the other reference patches, checks a complete horizontal line through the ramp, and tests flash timing, stereo audio and silence. A successful `check all` ends with **7 passed, 0 failed**.

FFplay provides an operational preview. On an SDR or unverified display path, use the numerical checks for signal verification. Retina mode scales the preview to 2560×1440. Assessing actual HDR brightness requires an HLG-capable display and a verified HDR playback path.

## Assets and licensing

The original Python code, zsh launchers, graph templates, ring artwork and documentation are distributed under the MIT license in LICENSE. The included IBM Plex Mono Regular font is distributed under the SIL Open Font License. Its copyright notice and license are included in assets/fonts/OFL.txt. [IBM Plex Mono on Google Fonts](https://fonts.google.com/specimen/IBM+Plex+Mono)

The bundled Europe/Rome TZif file comes from the IANA time zone database. It supplies Milan daylight-saving rules on all hosts. Refresh it if local time rules change. [IANA time zone database](https://www.iana.org/time-zones)

## Verification

**50p (1.7.0).** Both downloadable MP4s were decoded locally. Each contained 500 progressive frames spaced 20 ms apart, with the 1 kHz beeps alternating between right and left each second. The [sync regression test](check_signal_report.py) separately checks 3.2-second 1080p50 and 2160p50 MOV exports for 160 frames and four flash/tone pairs per channel at 0 ms measured offset.

**Recorded bars report (1.6.0).** In a manual macOS run on a 1080p25 SDR MOV with FFmpeg 9.1-tessus, all five metadata checks passed and all 21 sampled Y′/Cb/Cr codes matched exactly (maximum observed error: 0 codes; allowed: ±4). This result covers the sampled centers in frame zero. The [regression test](check_bar_report.py) also alters only yellow Cb in an FHD recording and verifies that the metadata still pass while that component fails.

**Recorded sync report (1.6.0).** In a local test of 3.2-second FHD SDR sync MOV exports at 24, 25, 30000/1001, 30, 60000/1001 and 60 fps, all four matched events on each stereo channel measured 0 ms at every rate. This checks generated files, not a physical output. The [QC regression test](check_signal_report.py) also checks that a 1 ms delay on the right channel alone fails the timing check and that an unreadable file returns ERROR rather than a measured FAIL.

**YouTube Live — manual ingest test, 9 December 2026.** With the optional preset at 1920×1080p30 (16:9), BT.709 SDR and 48 kHz stereo, the operator reported smooth playback and “Excellent” stream health after more than five minutes, with no repeat of the earlier low-bitrate warning. In a separate local RTMP test with static bars, the receiver measured 6800.5 kb/s of video payload (rounded) in each of twelve consecutive ten-second windows, with a keyframe every two seconds. This bitrate was measured at the local receiver, not by YouTube.

**Version 1.2.0 — macOS loopback.** All three local transport tests (SRT, UDP and RTMP) passed on a MacBook Pro M2 at 1920×1080 SDR, 25 fps. The tests used the received MKV recordings to verify the flash cadence and stereo tone alignment. The SRT test used Homebrew’s `ffmpeg-full` build.

On the `main` branch, GitHub Actions run #8 ran `check all` for FHD SDR, UHD SDR and UHD HDR HLG on macOS, Ubuntu 24.04 and Windows. Each of the nine jobs passed at all six frame rates (24, 25, 29.97, 30, 59.94 and 60 fps), for 54 successful combinations. The run completed without annotations. [View the test results](https://github.com/quincycodes/ffmpeg-broadcast-testcards/actions/runs/47956985907).

These automated checks measure the generated digital signals. Separate short renders exercised all playback modes on Linux with FFmpeg 7.1.5. Interactive playback on macOS and Windows and physical HDR output still require separate testing.

## Roadmap

- **Planned, hardware validation pending:** DeckLink SDI output, followed by return capture and loopback latency measurement on documented hardware.
- **2.0.0 (planned):** shared generator and analyzer profiles with measured values, expected values, tolerances and results.
