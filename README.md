# BlinkVeil 2.1

**What does your viewer already know?** In this eight-second tutorial, a name, a workplace and an employee ID appear on separate screens. All three connect to the same login. Change the audience and the edit changes.

[Download the interactive preview](https://raw.githubusercontent.com/Shivam-Sharma-IITI/BlinkVeil/genhacks-2.1/Try-BlinkVeil-2.1.html) · [Read the comparison](benchmark/holdout/README.md)

## Try it in a minute

Open the saved HTML file in Chrome or Edge. It works offline and uses only fictional clips with recorded scan results. The editor lets you preview changes. Use the full local app for new scans, your own files and new MP4 exports.

1. Leave **New viewer** selected. Click **Apply minimum plan**. The login is covered. Three fields remain visible.
2. Choose **Knows the login**. The mask is still there, but the connections return. The plan now suggests hiding three earlier clues.
3. Choose **Keep login visible** and apply the plan. Click **Preview in editor**. The exercise uses the exact screen cuts. For imported recordings the planner preserves the scan’s extra time buffers. Check whether nearby masks cover part of a detail you want to show.
4. In **Stress test**, choose **1f**. Frame 16 has a visible invitation despite all 37 mask checks passing. Choose **Inspect evidence**, then **Show repaired export** to see what changed.
5. Open **Results**. Explore the sign-in and ticket pair, a one-frame calendar notification and the CodeMirror false positive. Select **2.0 vs 2.1** for the original helpdesk failure.

The on-screen graph represents possible text matches. A viewer may recognize someone from a single field. Use **Privacy review → Public · mask all** and check the recording yourself before sharing.

## Run the full app

Windows with 64-bit Python 3.11 and the Python launcher is the tested setup. Extract the ZIP to a short path and double-click **Start BlinkVeil.cmd**. The first setup downloads packages into a project virtual environment. Later scans and exports run locally. Leave the server window open and press Ctrl+C in that window to stop it.

Manual PowerShell setup from this folder works too.

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe launch.py
~~~

The editor uses [127.0.0.1 on port 8786](http://127.0.0.1:8786/). Keep it on loopback. If the port is in use, set the BLINKVEIL_PORT environment variable to another free port before launch.

- **More tests** generates a new clip. Vary timing, text size, position, contrast, motion and a second simultaneous alert. Choose a delay and duration totaling at most 28 frames. The contact panel appears at frame 12 of a 40-frame clip. Fresh OCR and rechecking can take a minute or more on a CPU.
- **Open in editor** loads the original recording and the first-pass suggestions. Choose **Export → Render & verify**. Click a finding to see the exported pixels. Select the proposed regions you want, then **Repair selected & recheck**. A new render starts from the source. The repaired masks remain editable. The editor leaves findings overlapping disabled masks unchecked by default.
- **Open video** accepts MP4, MOV, WebM and AVI recordings up to 180 seconds and 300 MiB. The working copy is 1280 × 720 at 24 fps. With no masks selected, **Check again** runs the second pass on the working copy. It offers no unmasked download.
- **Privacy review** shows possible links, timing and coverage, including the union of manual and moving masks. The smallest group recommendation only addresses the displayed links. The public preset restores all automatic masks. Sharing presets keep manual masks.
- **Draw mask** and **Add keyword** cover other details. Keywords match whole OCR lines. Rescanning replaces automatic detections and repairs, preserving manual masks. Use the arrows for single frames, Space to play, R to compare and M to draw.
- **Report** saves categories, coordinates, times, counters and opaque group references. It omits filenames, OCR strings and user keywords. A report still reveals where sensitive fields appeared. Screen contents and audio in the original, local work copies and video downloads can be sensitive.

## What changed in 2.1

- **Audience planning** accounts for what viewers know and which fields must remain visible. Known details stay available even under a mask. If only one endpoint is editable, it must be masked. A link with both endpoints fixed is listed as unresolved. The remaining bipartite graph is solved for the fewest additional groups. The planner starts from your current coverage when opened through **Privacy review**. Existing edits stay in place. Audience assumptions are temporary and never sent to a server.
- **Authentication labels** now identify nearby four- to eight-digit codes, including spaced and split OCR runs. Short numbers alone do not activate this rule. On the [known helpdesk case](benchmark/helpdesk/visible.json), visible sign-in code frames fell from 24 to zero. The harmless “Reply to” label went from hidden on 60 frames to visible on all 60. Both builds covered the email and phone targets.
- **A fresh comparison** uses eight staged recordings made after the scanner freeze. BlinkVeil left a labeled target visible on zero of 384 frames, compared with 74 for Cleanroom Video Redactor. Codes and an employee ID account for 73 of the 74 frames. For email and phone alone, the result was 0 versus 1 exposed field-frame in 543. Both tools obscured a benign software version for 48 frames. A follow-up control check separated 32 compression artifacts from actual masks. See [inputs, original flags and limitations](benchmark/holdout/README.md).

## Earlier controlled stress tests

The studio replays these prior saved exports. These cases are separate from the eight fresh clips.


| Test | Before repair | After repair |
| --- | ---: | ---: |
| Clips with a labeled exposure in 12 controlled pairs | 15 / 24 | 0 / 24 |
| Frames with a labeled exposure across those clips | 52 | 0 |
| Frames with an obscured heading across those clips | 0 | 0 |
| Exposed frames in four additional challenges | 15 | 0 |

The 888 masked-frame checks in the first exports of the paired set all passed. Those checks examined the requested masks only. The separate grader checks the known text interiors in the MP4s, including areas that were never selected. Neither scanner gets the grader’s labels.

These are regression results on a small synthetic layout. They cannot establish accuracy on arbitrary footage. See [the evaluation guide](benchmark/V2.md) for methods, controls, missed cases during development and rerun commands.

## How it works

- **First scan** uses RapidOCR, a field-label classifier, patterns, optional keywords and patch tracking. Tracking can delay recognition of a different region that appears during scrolling.
- **Second pass** looks only at decoded output and optional user keywords. It examines every frame for visual changes, filters repeated translations, samples changed regions and checks the opening and ending screens. It can enlarge and contrast-stretch faint patches. Both passes use the same underlying recognizer. A recognizer mistake can survive both.
- **Repair** traces a match backward over stationary frames and follows matching lettering forward. The editor lets the user choose patches. It decodes the new output for mask checks and runs the second pass again.
- **Identity trail** connects account anchors to compatible visible fields across time. Matching account stems, workspaces or domains and ID digits are weak evidence. Shared mailboxes, ambiguous field matches and very short stems are filtered. A bipartite minimum vertex cover suggests the fewest distinct groups needed to interrupt the displayed connections. It does not minimize hidden pixel area or prove anonymity.

## Limits and local data

OCR is sampled, with up to 48 candidate regions per second pass and 100 raw findings. A partial pass is labeled. Motion, compression, punctuation, unfamiliar layouts, other scripts, small text and color-only changes can defeat detection. Screen time is measured after normalization, which may discard very short original frames. Face, QR code and handwriting coverage requires manual review. A zero count is never proof that a file is safe to share.

Audio is removed by default. Keeping it copies the first available track after AAC conversion, without speech analysis or redaction. The local app stores unencrypted temporary video and sometimes audio. It requests cleanup on clip close, after inactivity and on normal server shutdown. A crash or file lock can leave work files behind. Use a trusted computer and recordings you have permission to process.

## Provenance and tools

The earlier BlinkVeil editor was submitted to SLAY HACKS. Its [baseline source](https://github.com/Shivam-Sharma-IITI/BlinkVeil/tree/32f2dd8) includes local OCR, mask tracking, region checks, staged fixtures and simple name or employer links to emails. This release builds on that work with the paired stress test, second-pass discovery and repair, and multi-screen account links with minimum-group selection. The 2.1 update adds viewer knowledge, visibility constraints, contextual sign-in codes and a separate eight-clip comparison. The old demo describes the earlier edition.

OpenAI Codex assisted with design, implementation, test fixtures, evaluation, debugging, documentation and the walkthrough. The editor runs locally without a hosted language model. Components include [RapidOCR](https://github.com/RapidAI/RapidOCR), [ONNX Runtime](https://onnxruntime.ai/), [OpenCV](https://opencv.org/), [FFmpeg](https://ffmpeg.org/) via imageio-ffmpeg, FastAPI, Uvicorn, Pydantic, NumPy and Pillow. Inter and Lucide licenses are in static/. The earlier editor fixture shows CodeMirror 5, credited in the [browser benchmark](benchmark/README.md). The new recordings include CodeMirror 5 and Tabulator. Kokoro with the af_heart stock voice and kokoro-onnx produced the English narration. The model weights and comparison tool are excluded from the package.
## Local verification

Run these commands after installing the app requirements. The browser checks use Playwright with Chrome and exercise the application on fictional media.
 
~~~powershell
$env:BLINKVEIL_LONG_TESTS="1"
python -m unittest discover -s tests
python verify_trials.py
python benchmark/helpdesk/verify.py
python benchmark/holdout/score.py
python tests/identity_ui.py Try-BlinkVeil-2.1.html
python tests/ui.py Try-BlinkVeil-2.1.html --full
~~~

To rebuild the demo, run **python build_evidence.py** followed by **python make_preview.py**. The first script embeds crops and recordings from the fictional evaluation suite only. The local app starts on port 8786. See [evaluation instructions](benchmark/V2.md) for live export and import tests.
