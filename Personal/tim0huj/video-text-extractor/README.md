# Video Text Extractor

A small Windows GUI tool that samples frames from a video and uses OCR
(Tesseract) to pull out any on-screen text (captions, slides, signs, burned-in
subtitles, etc.), saving the results with timestamps to a `.txt` file.

> **Scope note:** this extracts text that is visually present in the video
> frames via OCR. It does **not** transcribe spoken audio, and it does not
> pull an existing embedded subtitle track (e.g. an `.srt` stream muxed into
> the file) — those are different problems with different tooling. Ask if you
> need either of those instead.

## Getting the .exe

This sandbox can't compile a native Windows binary directly (it's Linux), so
the `.exe` is built by the `Build Video Text Extractor EXE` GitHub Actions
workflow (`.github/workflows/build-video-text-extractor.yml`) on a
`windows-latest` runner. After it runs (on push to this branch, or manually
via "Run workflow"), download `VideoTextExtractor.exe` from the workflow
run's **Artifacts**.

The workflow installs Tesseract-OCR and bundles it into the exe, so the
result is standalone — no separate Tesseract install needed on the machine
that runs it.

## Building it yourself on Windows

1. Install Python 3.9+.
2. Install [Tesseract-OCR](https://github.com/UB-Mannheim/tesseract/wiki)
   (default install path `C:\Program Files\Tesseract-OCR`).
3. From this folder, run `build.bat`.
4. The exe is written to `dist\VideoTextExtractor.exe`.

## Running from source

```
pip install -r requirements.txt
python video_text_extractor.py          # launches the GUI
python video_text_extractor.py video.mp4 --interval 2 --lang eng   # CLI mode
```

## Usage

1. Launch `VideoTextExtractor.exe`.
2. Browse to a video file (`.mp4`, `.avi`, `.mkv`, `.mov`, `.wmv`, `.flv`).
3. Adjust "Sample every (sec)" (how often a frame is OCR'd — lower is more
   thorough but slower) and the OCR language code if needed.
4. Click **Extract Text**, wait for the progress bar, then **Save As...** to
   write the results to a `.txt` file.

## Notes

- Only additional languages available in the bundled Tesseract `tessdata`
  (English by default) will work; add more `.traineddata` files next to
  `tesseract.exe` in the build environment to support other languages.
- Detection quality depends on video resolution/contrast — small or
  low-contrast text may be missed.
