# BlinkVeil 2.1 evaluation

[Original measurements](report.json) · [Detector manifest](freeze.json) · [Inputs and annotations](inputs/annotations.json) · [Grade the exports](score.py)

## Finding

The clearest comparison is a calendar notification visible for one frame. Both tools covered the main address. An additional address appeared at frame 9, during a scroll. Inspect the [input](inputs/calendar.mp4), [BlinkVeil MP4](blinkveil/calendar.mp4) and [Cleanroom WebM](cleanroom/calendar.webm) or select **Results → Calendar invite** in the demo.

Across email and phone, the difference was **one exposed field-frame out of 543**. The much larger gap when counting all types is largely explained by the targeted code and employee ID cases. Different products have different scopes. This comparison cannot establish which product is more accurate overall.

## Results on the saved exports

| Field | Labeled field-frames | BlinkVeil 2.1 exposed | Cleanroom exposed |
| --- | ---: | ---: | ---: |
| Email | 484 | 0 | 1 |
| Phone | 59 | 0 | 0 |
| Sign-in code | 25 | 0 | 25 |
| Employee ID | 48 | 0 | 48 |
| Benign control | 417 | 48 raw flags | 80 raw flags |

A field-frame is one labeled field in one frame. Three visible addresses in a frame contribute three field-frames. The next table counts each frame at most once per metric, even with multiple fields.

| Metric | BlinkVeil first export | BlinkVeil after review | Cleanroom default export |
| --- | ---: | ---: | ---: |
| Frames with at least one exposed target | 0 / 384 | 0 / 384 | 74 / 384 |
| Raw control flags from glyph darkening | 48 / 384 | 48 / 384 | 80 / 384 |
| Control masks corroborated by a follow-up check | 48 / 384 | 48 / 384 | 48 / 384 |
| Cumulative wall time in seconds | 121.92 | 121.92 | 298.60 |
| Candidate regions skipped by the residual OCR budget | 0 | 0 | Unavailable |

The first pass rendered all suggested masks. BlinkVeil’s export check proposed zero new masks in these eight recordings, so the second column reuses those same exports. No human repairs changed these measurements. The [older controlled tests](../V2.md) include cases that required repairs.

Both products masked a **version number** in CodeMirror for all 48 frames. In BlinkVeil it appears as an IP address detection. Try **Results → CodeMirror editor → Review mistaken mask** and switch off the IP address group. You can check that both email groups remain selected. This supervised correction is excluded from the score. Masking other harmless pixels outside the labeled controls is unmeasured.

## Correction to the control interpretation

The original scorer flagged compression changes on thin dark lettering. This became clear after manually clearing the IP mask. The [downloaded correction](manual-review.mp4) visibly retains the version on all 48 frames, but the original scorer still flagged all 48. The cropped version matched the input with at least 0.9987 normalized correlation, and zero originally bright pixels turned black. Both email targets remained covered over all 51 labeled email field-frames. This supervised export is outside the automatic comparison.

We retained the original flags and ran a [second diagnostic](crosscheck.py) over every control in both tools. A corroborated solid mask requires over 10% of originally bright pixels (max channel above 160) to turn black (at most 48). The version was fully boxed by BlinkVeil and partially boxed by Cleanroom in every frame. For the calendar title, 32 of the original Cleanroom flags were compression artifacts. The region retained a correlation of at least 0.992 with the input, and no originally bright pixels became black. Both tools therefore covered a benign control on **48 frames each**. [Control audit](control-audit.json) · [Corrected export audit](manual-check.json)

This follow-up metric was added after inspecting errors and is reported separately. The frozen scanner, original scoring rule, saved automatic exports, raw counts and target exposure measurements are unchanged.

## Design and limits

- The source hashes and protocol in [freeze.json](freeze.json) were recorded before the browser fixtures were authored and rendered. The detector remained unchanged throughout. The timestamp and seed document the local run. They are not independent certification.
- Eight two-second, silent 1280 × 720 H.264 clips at 24 fps use fictional data. The fixtures include real CodeMirror 5.65.18 and Tabulator 6.3.1 components, a scrolling calendar, dark chat, a compressed receipt and a compressed portrait layout. The matched pair uses the same number and timing under **Your verification code** and **Ticket number**. The capture script measures the rendered DOM ranges separately from the scanners.
- This is a small, self-authored holdout. The layouts were new to this build. The underlying problem types were already known. Repeated frames and the matched pair are correlated. Neither synthetic UI nor scripted motion measures real-world usage, consented user behavior, unfamiliar scripts, speech, faces or resistance to adversarial inputs.
- Both runs received the identical input hashes with default detection categories, empty custom terms, automatic selections and solid black masks. We used the [Cleanroom AI Video Redactor source at 6cfaadd](https://github.com/cleanroom-ai/video-redaction/tree/6cfaadd80ac356e1de830da3cd61464c3c087a79), core v0.1.7, and its standard browser UI in local Chrome. No tracking or detection code was modified. [The comparison runner](compare.py) uses the file chooser and the export flow. The comparison tool and its model files are not distributed here.
- The scorer decodes both exports directly at the source frame rate. In each DOM region it separates darker or brighter glyph pixels with a luminance midpoint between the CSS foreground and median source pixel. Pixels already black in the source are excluded. A pixel is black when its maximum color channel is at most 48. More than 2% of eligible glyph pixels remaining nonblack counts as exposure. More than 10% turning black counts as a control obscured. This tests black coverage, not legibility or the sensitivity of a particular string. A full-frame blackout would fail every control.
- Times include normal import, scan, render and verification on one Windows computer under varying load. The Python pipeline includes normalization and its first OCR startup. The Chrome timer starts after browser engine readiness and stops at the verification message, before saving the download. Native and browser runtimes differ. Treat timings as observations, not a speed ranking.
- [The known helpdesk failure](../helpdesk/visible.json) was used to develop the code detector. The older trials, helpdesk and identity tutorial are excluded from the eight-clip measurements.

## Reproduction

From the project root with the app requirements installed, run the following commands. They verify scanner file hashes with normalized newlines and then decode the bundled clips. No browser, new OCR run or network access is needed.

~~~powershell
python benchmark/holdout/lock.py
python benchmark/holdout/score.py --inputs
python benchmark/holdout/score.py
python benchmark/holdout/crosscheck.py
python benchmark/holdout/crosscheck.py benchmark/holdout/manual-review.mp4
python benchmark/helpdesk/verify.py
~~~

For fresh timing, use a disposable copy of the project and move the **blinkveil** and **cleanroom** output folders aside in that copy. Both runners resume when a per-clip JSON file already exists. Retain **inputs** and **freeze.json**. Run the following commands with Python 3.11, Playwright, Chrome and the separately prepared Cleanroom checkout. The latter must be at the pinned commit, with npm dependencies and vendor assets already installed using that project's setup. The runner starts and stops its static server on 127.0.0.1 port 18863. Run the tools sequentially.

~~~powershell
python benchmark/holdout/run.py
python benchmark/holdout/compare.py PATH_TO_CLEANROOM_CHECKOUT
python benchmark/holdout/score.py
~~~

For the capture process, see [capture.py](capture.py). In a disposable directory, install codemirror@5.65.18 and tabulator-tables@6.3.1 with npm. Pass the resulting node_modules path to the script and choose a new destination with --out. Chrome version, fonts and codec differences may change rendered pixels. Use the saved inputs for exact comparison.
