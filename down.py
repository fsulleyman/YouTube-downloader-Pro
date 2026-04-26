import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import yt_dlp


class YouTubeDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Video Downloader")
        self.root.geometry("700x420")
        self.root.resizable(False, False)

        self.url_var = tk.StringVar()
        self.path_var = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Downloads"))
        self.format_var = tk.StringVar(value="video")
        self.status_var = tk.StringVar(value="Ready")

        self.build_ui()

    def build_ui(self):
        main = ttk.Frame(self.root, padding=20)
        main.pack(fill="both", expand=True)

        title = ttk.Label(main, text="YouTube Downloader", font=("Segoe UI", 18, "bold"))
        title.pack(anchor="w", pady=(0, 15))

        ttk.Label(main, text="YouTube URL:").pack(anchor="w")
        ttk.Entry(main, textvariable=self.url_var, width=85).pack(fill="x", pady=(5, 15))

        ttk.Label(main, text="Save folder:").pack(anchor="w")
        folder_frame = ttk.Frame(main)
        folder_frame.pack(fill="x", pady=(5, 15))

        ttk.Entry(folder_frame, textvariable=self.path_var, width=68).pack(side="left", fill="x", expand=True)
        ttk.Button(folder_frame, text="Browse", command=self.choose_folder).pack(side="left", padx=(10, 0))

        ttk.Label(main, text="Download type:").pack(anchor="w")
        type_frame = ttk.Frame(main)
        type_frame.pack(anchor="w", pady=(5, 15))

        ttk.Radiobutton(type_frame, text="Video (MP4)", variable=self.format_var, value="video").pack(side="left", padx=(0, 15))
        ttk.Radiobutton(type_frame, text="Audio only (MP3)", variable=self.format_var, value="audio").pack(side="left")

        self.progress = ttk.Progressbar(main, mode="determinate", length=640)
        self.progress.pack(pady=(10, 10))

        self.percent_label = ttk.Label(main, text="0%")
        self.percent_label.pack(anchor="w")

        ttk.Button(main, text="Download", command=self.start_download).pack(pady=(15, 10))

        ttk.Label(main, text="Status:").pack(anchor="w")
        self.status_box = tk.Text(main, height=8, width=82, state="disabled")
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
            self.status_var.set("Processing finished file...")
            self.log("Download finished. Processing file...")

    def start_download(self):
        url = self.url_var.get().strip()
        save_path = self.path_var.get().strip()
        mode = self.format_var.get()

        if not url:
            messagebox.showerror("Error", "Please enter a YouTube URL.")
            return

        if not os.path.exists(save_path):
            messagebox.showerror("Error", "The selected folder does not exist.")
            return

        self.progress["value"] = 0
        self.percent_label.config(text="0%")
        self.status_var.set("Starting...")
        self.status_box.config(state="normal")
        self.status_box.delete("1.0", "end")
        self.status_box.config(state="disabled")

        thread = threading.Thread(target=self.download_video, args=(url, save_path, mode), daemon=True)
        thread.start()

    def download_video(self, url, save_path, mode):
        try:
            self.log(f"URL: {url}")
            self.log(f"Saving to: {save_path}")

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
                info = ydl.extract_info(url, download=False)
                title = info.get("title", "Unknown title")
                self.log(f"Title: {title}")
                self.log("Starting download...")
                ydl.download([url])

            self.status_var.set("Completed")
            self.log("Done.")
            messagebox.showinfo("Success", "Download completed successfully.")

        except Exception as e:
            self.status_var.set("Failed")
            self.log(f"Error: {e}")
            messagebox.showerror("Download Error", str(e))


if __name__ == "__main__":
    root = tk.Tk()
    app = YouTubeDownloaderApp(root)
    root.mainloop()