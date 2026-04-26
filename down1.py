import os
import threading
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import yt_dlp
import whisper


class YouTubeDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Video Downloader")
        self.root.geometry("800x600")
        self.root.resizable(False, False)

        self.url_var = tk.StringVar()
        self.path_var = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Downloads"))
        self.format_var = tk.StringVar(value="video")
        self.start_time_var = tk.StringVar()
        self.end_time_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready")

        self.build_ui()

    def build_ui(self):
        main = ttk.Frame(self.root, padding=20)
        main.pack(fill="both", expand=True)

        title = ttk.Label(main, text="YouTube Downloader", font=("Segoe UI", 18, "bold"))
        title.pack(anchor="w", pady=(0, 15))

        ttk.Label(main, text="YouTube URL:").pack(anchor="w")
        ttk.Entry(main, textvariable=self.url_var, width=90).pack(fill="x", pady=(5, 15))

        ttk.Label(main, text="Save folder:").pack(anchor="w")
        folder_frame = ttk.Frame(main)
        folder_frame.pack(fill="x", pady=(5, 15))

        ttk.Entry(folder_frame, textvariable=self.path_var, width=70).pack(side="left", fill="x", expand=True)
        ttk.Button(folder_frame, text="Browse", command=self.choose_folder).pack(side="left", padx=(10, 0))

        ttk.Label(main, text="Download type:").pack(anchor="w")
        type_frame = ttk.Frame(main)
        type_frame.pack(anchor="w", pady=(5, 15))

        ttk.Radiobutton(type_frame, text="Video (MP4)", variable=self.format_var, value="video").pack(side="left", padx=(0, 15))
        ttk.Radiobutton(type_frame, text="Audio only (MP3)", variable=self.format_var, value="audio").pack(side="left", padx=(0, 15))
        ttk.Radiobutton(type_frame, text="Thumbnail only", variable=self.format_var, value="thumbnail").pack(side="left", padx=(0, 15))
        ttk.Radiobutton(type_frame, text="Transcribe video", variable=self.format_var, value="transcribe").pack(side="left")

        ttk.Label(main, text="Optional trimming for video only:").pack(anchor="w", pady=(5, 0))

        trim_frame = ttk.Frame(main)
        trim_frame.pack(anchor="w", pady=(5, 15))

        ttk.Label(trim_frame, text="Start time:").pack(side="left")
        ttk.Entry(trim_frame, textvariable=self.start_time_var, width=15).pack(side="left", padx=(5, 15))

        ttk.Label(trim_frame, text="End time:").pack(side="left")
        ttk.Entry(trim_frame, textvariable=self.end_time_var, width=15).pack(side="left", padx=(5, 15))

        ttk.Label(trim_frame, text="Example: 00:01:20").pack(side="left")

        self.progress = ttk.Progressbar(main, mode="determinate", length=720)
        self.progress.pack(pady=(10, 10))

        self.percent_label = ttk.Label(main, text="0%")
        self.percent_label.pack(anchor="w")

        ttk.Button(main, text="Start", command=self.start_download).pack(pady=(15, 10))

        ttk.Label(main, text="Status:").pack(anchor="w")
        self.status_box = tk.Text(main, height=11, width=94, state="disabled")
        self.status_box.pack(pady=(5, 0))

        status_bar = ttk.Label(main, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", pady=(15, 0))

    def choose_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.path_var.set(folder)

    def log(self, message):
        self.status_box.config(state="normal")
        self.status_box.insert("end", message + "\n")
        self.status_box.see("end")
        self.status_box.config(state="disabled")

    def progress_hook(self, d):
        if d["status"] == "downloading":
            downloaded = d.get("downloaded_bytes", 0)
            total = d.get("total_bytes") or d.get("total_bytes_estimate", 0)

            if total:
                percent = int(downloaded * 100 / total)
                self.progress["value"] = percent
                self.percent_label.config(text=f"{percent}%")
                self.status_var.set("Downloading...")

        elif d["status"] == "finished":
            self.progress["value"] = 100
            self.percent_label.config(text="100%")
            self.status_var.set("Processing file...")
            self.log("Download finished. Processing file...")

    def start_download(self):
        url = self.url_var.get().strip()
        save_path = self.path_var.get().strip()
        mode = self.format_var.get()
        start_time = self.start_time_var.get().strip()
        end_time = self.end_time_var.get().strip()

        if not url:
            messagebox.showerror("Error", "Please enter a YouTube URL.")
            return

        if not os.path.exists(save_path):
            messagebox.showerror("Error", "The selected folder does not exist.")
            return

        if mode != "video" and (start_time or end_time):
            messagebox.showerror("Error", "Trimming is only available for video downloads.")
            return

        if start_time and not end_time:
            messagebox.showerror("Error", "Please enter an end time for trimming.")
            return

        if end_time and not start_time:
            messagebox.showerror("Error", "Please enter a start time for trimming.")
            return

        self.progress["value"] = 0
        self.percent_label.config(text="0%")
        self.status_var.set("Starting...")

        self.status_box.config(state="normal")
        self.status_box.delete("1.0", "end")
        self.status_box.config(state="disabled")

        thread = threading.Thread(
            target=self.download_file,
            args=(url, save_path, mode, start_time, end_time),
            daemon=True
        )
        thread.start()

    def download_file(self, url, save_path, mode, start_time, end_time):
        try:
            self.log(f"URL: {url}")
            self.log(f"Saving to: {save_path}")

            if mode == "thumbnail":
                self.download_thumbnail(url, save_path)
                return

            if mode == "transcribe":
                self.transcribe_video(url, save_path)
                return

            if mode == "video":
                ydl_opts = {
                    "outtmpl": os.path.join(save_path, "%(title)s.%(ext)s"),
                    "format": "bestvideo+bestaudio/best",
                    "merge_output_format": "mp4",
                    "progress_hooks": [self.progress_hook],
                    "noplaylist": True,
                    "quiet": True,
                }

            else:
                ydl_opts = {
                    "outtmpl": os.path.join(save_path, "%(title)s.%(ext)s"),
                    "format": "bestaudio/best",
                    "progress_hooks": [self.progress_hook],
                    "noplaylist": True,
                    "quiet": True,
                    "postprocessors": [
                        {
                            "key": "FFmpegExtractAudio",
                            "preferredcodec": "mp3",
                            "preferredquality": "192",
                        }
                    ],
                }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get("title", "Unknown title")
                self.log(f"Title: {title}")

                downloaded_file = ydl.prepare_filename(info)

                if mode == "video":
                    downloaded_file = os.path.splitext(downloaded_file)[0] + ".mp4"

            if mode == "video" and start_time and end_time:
                self.trim_video(downloaded_file, start_time, end_time)

            self.status_var.set("Completed")
            self.log("Done.")
            messagebox.showinfo("Success", "Task completed successfully.")

        except Exception as e:
            self.status_var.set("Failed")
            self.log(f"Error: {e}")
            messagebox.showerror("Error", str(e))

    def download_thumbnail(self, url, save_path):
        try:
            self.status_var.set("Downloading thumbnail...")
            self.log("Downloading thumbnail...")

            ydl_opts = {
                "outtmpl": os.path.join(save_path, "%(title)s.%(ext)s"),
                "skip_download": True,
                "writethumbnail": True,
                "quiet": True,
                "noplaylist": True,
                "postprocessors": [
                    {
                        "key": "FFmpegThumbnailsConvertor",
                        "format": "jpg",
                    }
                ],
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get("title", "Unknown title")

            self.progress["value"] = 100
            self.percent_label.config(text="100%")
            self.status_var.set("Completed")
            self.log(f"Thumbnail downloaded for: {title}")
            messagebox.showinfo("Success", "Thumbnail downloaded successfully.")

        except Exception as e:
            self.status_var.set("Failed")
            self.log(f"Thumbnail Error: {e}")
            messagebox.showerror("Thumbnail Error", str(e))

    def transcribe_video(self, url, save_path):
        try:
            self.status_var.set("Downloading audio...")
            self.log("Downloading audio for transcription...")

            ydl_opts = {
                "outtmpl": os.path.join(save_path, "%(title)s.%(ext)s"),
                "format": "bestaudio/best",
                "quiet": True,
                "noplaylist": True,
                "progress_hooks": [self.progress_hook],
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get("title", "transcription")
                original_file = ydl.prepare_filename(info)
                audio_file = os.path.splitext(original_file)[0] + ".mp3"

            self.log("Loading Whisper model...")
            self.status_var.set("Loading Whisper model...")

            model = whisper.load_model("base")

            self.log("Transcribing audio. This may take some time...")
            self.status_var.set("Transcribing...")

            result = model.transcribe(audio_file)

            transcript_file = os.path.join(save_path, f"{title}_transcript.txt")

            with open(transcript_file, "w", encoding="utf-8") as f:
                f.write(result["text"])

            self.progress["value"] = 100
            self.percent_label.config(text="100%")
            self.status_var.set("Completed")
            self.log(f"Transcript saved as: {transcript_file}")

            messagebox.showinfo("Success", "Video transcription completed successfully.")

        except Exception as e:
            self.status_var.set("Failed")
            self.log(f"Transcription Error: {e}")
            messagebox.showerror("Transcription Error", str(e))

    def trim_video(self, input_file, start_time, end_time):
        if not os.path.exists(input_file):
            self.log("Could not find downloaded video for trimming.")
            return

        folder = os.path.dirname(input_file)
        filename = os.path.basename(input_file)
        name, ext = os.path.splitext(filename)

        output_file = os.path.join(folder, f"{name}_trimmed{ext}")

        self.status_var.set("Trimming video...")
        self.log(f"Trimming from {start_time} to {end_time}...")

        command = [
            "ffmpeg",
            "-y",
            "-i", input_file,
            "-ss", start_time,
            "-to", end_time,
            "-c", "copy",
            output_file
        ]

        subprocess.run(command, check=True)

        self.log(f"Trimmed video saved as: {output_file}")


if __name__ == "__main__":
    root = tk.Tk()
    app = YouTubeDownloaderApp(root)
    root.mainloop()