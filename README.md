# BlinkVeil

**Catch the private details that flash past in a screen recording.** BlinkVeil runs locally. Review an exposure in its original frame, hide repeated details together, follow scrolling text and check the actual exported MP4.

## Try it in 30 seconds

[Download the interactive demo](https://github.com/Shivam-Sharma-IITI/BlinkVeil/raw/refs/heads/main/Try-BlinkVeil.html) and open the saved HTML file in Chrome or Edge. It runs offline with five fictional recordings, saved detections and reference exports. No installation is needed.

Choose **Original**, play the first clip and count how often the email appears. Then click **Brief exposure**. For a second challenge, try **Samples → Scattered clues → Deselect all → Privacy review**.

The preview lets you experiment with edits. Use the Python app below for new scans, your own recordings and custom MP4 exports.

## Run locally

On Windows, extract the source archive to a short path. Install 64-bit Python 3.11 with the Python launcher. Double-click **Start BlinkVeil.cmd**. The first launch downloads Python packages and creates an isolated environment. Later scans and exports run offline. Keep the server window open while editing. Press Ctrl+C there to stop it.

For manual setup in PowerShell, run these commands in the folder containing app.py.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open [BlinkVeil on this computer](http://127.0.0.1:8766). If needed, set `$env:BLINKVEIL_PORT = "8767"` before starting the server and visit that port. Tested on Windows with Python 3.11 and Chrome. No external AI service, API key or Node installation is needed to run the editor.

## Try three challenges

1. **Catch a quarter second.** On the opening clip choose **Original** and play once. Count the email appearances. **Brief exposure** jumps to frame 197 at 8.21 seconds. Switch to **Redacted** and expand **Email address**. One switch controls all three appearances.
2. **Connect separate screens.** Under **Samples**, choose **Scattered clues**. Click **Deselect all → Privacy review**. A name resembles an email handle and an employer matches a domain. Click a timestamp to investigate. Choose **Public** to restore all automatic masks or **Team** to leave names and workplaces visible. Presets reset automatic edits and keep manual masks. These links are suggestions and can be wrong.
3. **Follow the scroll.** Choose **Scrolling contacts**. Play it or step through with the arrow keys. The email and phone move up while the group title stays visible.

## Edit and export

- **Open video** accepts MP4, MOV, WebM and AVI files up to 180 seconds and 300 MiB. The working copy is a silent 1280 × 720 video at 24 fps. Scan time depends on CPU speed and how often the screen changes.
- Use **Rescan** for a fresh scan of any sample. **Add keyword** accepts up to 15 phrases and masks matching text lines. A rescan replaces automatic edits and keeps manually drawn masks.
- Click a timeline segment to jump to a detection. Switch groups or individual appearances on and off. **Draw mask** covers other details. Adjust its rectangle and time range. End times are exclusive. A tracked mask edit adjusts the base rectangle for its entire track.
- **Export video → Render & verify** burns opaque rectangles into a new MP4. Audio is removed by default. Selecting **Keep original audio** includes the first available audio track, re-encoded to AAC. Speech is never analyzed or redacted.
- Download **Report** and **Save MP4** before switching clips or refreshing. Watch the final video and listen to any retained audio before sharing. The preview uses browser overlays and timing can lag during playback or seeking.

## How it works

OpenCV compares small grayscale frames and triggers additional OCR when the image changes. RapidOCR runs pretrained text detection and recognition locally through ONNX Runtime. Nearly identical screens can reuse previous results. Patterns identify email, phone, IPv4, path and credential candidates. A small nearest-neighbor classifier uses character n-grams from hand-labeled field names and nearby layout to suggest names, employers, addresses and IDs. It can abstain on unfamiliar labels.

A template tracker follows matched regions between OCR scans. The timeline includes a time margin for transitions. Equal recognized values share a group ID. Simple text matching links name prefixes or employer names to email components across appearances at least half a second apart. Privacy review compares each suggested region with its own selected mask. A matching manual mask may therefore still prompt a warning.

FFmpeg renders the output. BlinkVeil decodes it and checks the interiors of selected masks, allowing up to three pixels around edges and channel values up to 35. A failed check blocks normal download. The report contains timings, categories and positions. It omits the input filename, recognized text and keywords. A successful check only confirms dark pixels at selected positions. It cannot detect an overlooked detail.

## Evidence and limits

Three [staged Chrome recordings](benchmark/README.md) use fictional data and text positions measured from the browser. With no custom keywords, the previous build covered 6 of 9 targets on every labeled frame. The new build covered 9 of 9 and left all 8 controls untouched. Scrolling coverage rose from 110 to 144 of 144 region checks. These small controlled tests cannot predict performance on other recordings.

Run from the project folder in the installed environment.

```powershell
$env:BLINKVEIL_LONG_TESTS = "1"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe check_sample.py
.\.venv\Scripts\python.exe benchmark/score.py
```

The first command group includes the three-minute boundary tests. The sample check rescans and exports the opening clip and tests 630 known text regions across frames. The benchmark refreshes benchmark/results.json.

BlinkVeil is intended for clear English desktop text. Fast motion, brief changes, unfamiliar layouts, small text and OCR mistakes can cause misses or extra masks. Faces, handwriting and QR codes need manual review. Temporary working files include unencrypted video and may include audio even if the export is silent. The loopback server requests cleanup when a clip closes, after an hour without activity or on normal shutdown. Crashes or file locks can leave data behind. Work on a trusted machine with recordings you have permission to process. Keep the server on loopback.

## Credits

OpenAI Codex assisted with design, implementation, fictional fixtures, testing and documentation. The submitted walkthrough uses the creator's own voice. An earlier draft used OpenAI Sound for temporary narration. Runtime components include [RapidOCR](https://github.com/RapidAI/RapidOCR), [ONNX Runtime](https://onnxruntime.ai/), [OpenCV](https://opencv.org/), [FFmpeg](https://ffmpeg.org/) through [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg), [FastAPI](https://fastapi.tiangolo.com/), Uvicorn and NumPy. Inter and Lucide licenses are included in static/. The editor fixture shows CodeMirror 5. See the benchmark guide for its credits and optional recapture steps.
