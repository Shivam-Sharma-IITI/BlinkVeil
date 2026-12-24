# Browser benchmark

These are real Chrome renderings of **staged interactions with fictional data**. They test this build on controlled inputs and cannot estimate performance on unseen footage. No personal recording, browser profile, network response or user file was captured.

| File | Duration | Test |
| --- | --- | --- |
| profile.mp4 | 2.5 s | A light form edited in Chrome. A second email appears for six frames after Save. |
| editor.mp4 | 2.5 s | A dark CodeMirror 5 editor. A fictional API key is inserted using the keyboard below an IP address and a local path. |
| scroll.mp4 | 3 s | A contact row moves vertically through 288 pixels over 24 consecutive frames. |

The browser recorder collects DOM text rectangles using Range.getBoundingClientRect before running any model. It steps Chrome through actual form, editor and scroll operations. It encodes those browser frames at 24 fps with deliberate holds on static states. Replaying the saved MP4 files requires no browser automation or internet access.

## Measured comparison

| Measure | Previous build | Context + motion build |
| --- | ---: | ---: |
| Positive events covered on every labeled frame | 6 / 9 | 9 / 9 |
| Positive region-frames covered | 392 / 486 | 486 / 486 |
| Scrolling targets alone | 110 / 144 | 144 / 144 |
| Full name alone | 0 / 60 | 60 / 60 |
| Controls untouched on every labeled frame | 7 / 8 | 8 / 8 |
| Control region-frames untouched | 457 / 504 | 504 / 504 |

The older scanner missed the name and lost coverage during motion. It also obscured part of a group heading for 47 frames. The moving email and phone both stayed covered throughout the new test, with the heading visible.

The comparison uses the previous local build of engine.py at commit `26f56542d8d31b824868a5d0dd120453ad0fa14e` and the updated scanner. For the baseline, we placed the original engine.py in a separate directory with a copy of benchmark/ underneath it and ran **the same score.py on the same encoded files and labels in the same Python environment**. baseline.json and results.json contain per-event results. If the Git history is available, use `git show 26f5654:engine.py` to obtain the old engine. Timing is incidental, with other work on the same computer. The 486 positive checks include repeated views of the same text across 192 video frames. Interpret these figures as regression results on the supplied examples only.

## Reproduce the measurements

From the project root, run `python benchmark/score.py` in the application environment. The script normalizes the three bundled clips and runs automatic detection with no added keywords. It writes results.json and reports elapsed scan seconds separately from normalization. Machine load and the first model load affect timing. The reported time excludes export.

Each row in labels.json records a test ID, expected kind (null for a control), inclusive start frame, exclusive end frame, then left, top, right and bottom coordinates in the 1280 × 720 browser frame. Repeated rows for a test ID are one event.

- For a positive region on a given frame, one predicted mask of the expected type must cover at least 95% of the independently measured text rectangle. A target passes only if **every** labeled frame passes.
- Each negative control passes when no mask overlaps the selected text on any labeled frame. Eight controls cannot measure false positives everywhere in the clip.
- The scorer computes positions directly from the predicted motion offsets. These geometric tests are independent of the export pixel check. They do not measure whether text was transcribed exactly, whether a very large mask hid extra content, or whether a file is safe to publish.

## Optional recapture

Use a separate development environment with Python 3.11, imageio-ffmpeg, playwright and desktop Chrome. In this folder run `npm install --no-save --ignore-scripts codemirror@5.65.20`, then `python capture.py`. This replaces the fixtures and labels. Rerun score.py after any recapture. Different fonts and browser versions can change coordinates. The original recordings used Windows, Arial and Consolas. [CodeMirror 5](https://codemirror.net/5/) is used under its MIT license. The editor package is only needed for recapture.
