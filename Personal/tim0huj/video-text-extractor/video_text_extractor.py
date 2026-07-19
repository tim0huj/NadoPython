"""
Video Text Extractor
=====================
Samples frames from a video at a fixed interval, runs OCR on each frame,
and writes any on-screen text it finds (with timestamps) to a .txt file.

GUI usage:   double-click the built .exe (or `python video_text_extractor.py`)
CLI usage:   video_text_extractor.py <video_path> [--interval SECONDS] [--lang LANG] [--output PATH]
"""

import argparse
import os
import sys
import threading
from datetime import timedelta

import cv2
import pytesseract


def resource_path(relative_path):
    """Resolve a path to bundled resources, whether running from source or frozen by PyInstaller."""
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def configure_tesseract():
    """Point pytesseract at a bundled Tesseract-OCR install if one was packaged into the exe."""
    bundled_dir = resource_path("tesseract")
    bundled_exe = os.path.join(bundled_dir, "tesseract.exe")
    if os.path.exists(bundled_exe):
        pytesseract.pytesseract.tesseract_cmd = bundled_exe
        # Tesseract expects TESSDATA_PREFIX to point at the directory that
        # directly contains the *.traineddata files.
        tessdata_dir = os.path.join(bundled_dir, "tessdata")
        os.environ["TESSDATA_PREFIX"] = tessdata_dir if os.path.isdir(tessdata_dir) else bundled_dir


def format_timestamp(seconds):
    return str(timedelta(seconds=int(seconds)))


def extract_text_from_video(video_path, interval_sec=2.0, lang="eng", progress_callback=None, cancel_event=None):
    """
    Sample the video every `interval_sec` seconds, OCR each sampled frame, and
    return a list of (timestamp_str, text) tuples for frames where new text was found.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video file: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_interval = max(int(fps * interval_sec), 1)

    results = []
    last_text = ""
    frame_idx = 0

    try:
        while True:
            if cancel_event is not None and cancel_event.is_set():
                break

            if frame_idx % frame_interval == 0:
                ret, frame = cap.read()
                if not ret:
                    break
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                text = pytesseract.image_to_string(gray, lang=lang).strip()
                if text and text != last_text:
                    results.append((format_timestamp(frame_idx / fps), text))
                    last_text = text
            else:
                ret = cap.grab()
                if not ret:
                    break

            if progress_callback and total_frames:
                progress_callback(min(frame_idx / total_frames * 100, 100))

            frame_idx += 1
    finally:
        cap.release()

    if progress_callback:
        progress_callback(100)

    return results


def save_results(results, output_path):
    with open(output_path, "w", encoding="utf-8") as f:
        if not results:
            f.write("No text detected.\n")
            return
        for timestamp, text in results:
            f.write(f"[{timestamp}]\n{text}\n\n")


def run_cli(args):
    configure_tesseract()
    output_path = args.output or os.path.splitext(args.video_path)[0] + "_text.txt"

    def progress(pct):
        print(f"\rProcessing... {pct:5.1f}%", end="", flush=True)

    results = extract_text_from_video(args.video_path, args.interval, args.lang, progress_callback=progress)
    print()
    save_results(results, output_path)
    print(f"Found {len(results)} text block(s). Saved to: {output_path}")


def run_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    configure_tesseract()

    class App:
        def __init__(self, root):
            self.root = root
            root.title("Video Text Extractor")
            root.geometry("560x420")
            root.resizable(False, False)

            self.video_path = tk.StringVar()
            self.interval = tk.DoubleVar(value=2.0)
            self.lang = tk.StringVar(value="eng")
            self.status = tk.StringVar(value="Choose a video file to begin.")
            self.cancel_event = threading.Event()
            self.results = []

            frm = ttk.Frame(root, padding=12)
            frm.pack(fill="both", expand=True)

            row = ttk.Frame(frm)
            row.pack(fill="x", pady=4)
            ttk.Label(row, text="Video file:").pack(side="left")
            ttk.Entry(row, textvariable=self.video_path, width=45).pack(side="left", padx=6)
            ttk.Button(row, text="Browse...", command=self.browse_video).pack(side="left")

            row2 = ttk.Frame(frm)
            row2.pack(fill="x", pady=4)
            ttk.Label(row2, text="Sample every (sec):").pack(side="left")
            ttk.Entry(row2, textvariable=self.interval, width=6).pack(side="left", padx=6)
            ttk.Label(row2, text="OCR language:").pack(side="left", padx=(20, 0))
            ttk.Entry(row2, textvariable=self.lang, width=8).pack(side="left", padx=6)

            btn_row = ttk.Frame(frm)
            btn_row.pack(fill="x", pady=10)
            self.start_btn = ttk.Button(btn_row, text="Extract Text", command=self.start_extraction)
            self.start_btn.pack(side="left")
            self.cancel_btn = ttk.Button(btn_row, text="Cancel", command=self.cancel, state="disabled")
            self.cancel_btn.pack(side="left", padx=6)

            self.progress = ttk.Progressbar(frm, orient="horizontal", mode="determinate", length=520)
            self.progress.pack(pady=6)

            ttk.Label(frm, textvariable=self.status).pack(anchor="w")

            self.text_box = tk.Text(frm, height=12, wrap="word")
            self.text_box.pack(fill="both", expand=True, pady=8)

            self.save_btn = ttk.Button(frm, text="Save As...", command=self.save_as, state="disabled")
            self.save_btn.pack(anchor="e")

        def browse_video(self):
            path = filedialog.askopenfilename(
                title="Select a video file",
                filetypes=[("Video files", "*.mp4 *.avi *.mkv *.mov *.wmv *.flv"), ("All files", "*.*")],
            )
            if path:
                self.video_path.set(path)

        def start_extraction(self):
            path = self.video_path.get().strip()
            if not path or not os.path.isfile(path):
                messagebox.showerror("Error", "Please choose a valid video file first.")
                return

            self.cancel_event.clear()
            self.start_btn.config(state="disabled")
            self.cancel_btn.config(state="normal")
            self.save_btn.config(state="disabled")
            self.text_box.delete("1.0", tk.END)
            self.progress["value"] = 0
            self.status.set("Processing...")

            thread = threading.Thread(target=self._run_extraction, args=(path,), daemon=True)
            thread.start()

        def _run_extraction(self, path):
            try:
                results = extract_text_from_video(
                    path,
                    interval_sec=max(self.interval.get(), 0.1),
                    lang=self.lang.get().strip() or "eng",
                    progress_callback=lambda pct: self.root.after(0, self._update_progress, pct),
                    cancel_event=self.cancel_event,
                )
                self.root.after(0, self._on_done, results)
            except Exception as exc:
                self.root.after(0, self._on_error, str(exc))

        def _update_progress(self, pct):
            self.progress["value"] = pct

        def _on_done(self, results):
            self.results = results
            self.start_btn.config(state="normal")
            self.cancel_btn.config(state="disabled")
            self.save_btn.config(state="normal" if results else "disabled")
            if results:
                self.status.set(f"Done. Found {len(results)} text block(s).")
                for timestamp, text in results:
                    self.text_box.insert(tk.END, f"[{timestamp}]\n{text}\n\n")
            else:
                self.status.set("Done. No text detected.")

        def _on_error(self, message):
            self.start_btn.config(state="normal")
            self.cancel_btn.config(state="disabled")
            self.status.set("Error.")
            messagebox.showerror("Extraction failed", message)

        def cancel(self):
            self.cancel_event.set()
            self.status.set("Cancelling...")

        def save_as(self):
            if not self.results:
                return
            path = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text file", "*.txt")],
                initialfile=os.path.splitext(os.path.basename(self.video_path.get()))[0] + "_text.txt",
            )
            if path:
                save_results(self.results, path)
                messagebox.showinfo("Saved", f"Saved to:\n{path}")

    root = tk.Tk()
    App(root)
    root.mainloop()


def main():
    if len(sys.argv) > 1:
        parser = argparse.ArgumentParser(description="Extract on-screen text from a video using OCR.")
        parser.add_argument("video_path", help="Path to the video file")
        parser.add_argument("--interval", type=float, default=2.0, help="Seconds between sampled frames (default: 2.0)")
        parser.add_argument("--lang", default="eng", help="Tesseract language code (default: eng)")
        parser.add_argument("--output", default=None, help="Output .txt path (default: <video_name>_text.txt)")
        run_cli(parser.parse_args())
    else:
        run_gui()


if __name__ == "__main__":
    main()
