import os
import re
import threading
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path

try:
    import customtkinter as ctk
except ImportError:
    print("Installing customtkinter...")
    import subprocess
    subprocess.check_call([__import__("sys").executable, "-m", "pip", "install", "customtkinter"])
    import customtkinter as ctk

try:
    from google_translate_py import Translator  # type: ignore
except ImportError:
    print("Installing translation library...")
    import subprocess
    subprocess.check_call([__import__("sys").executable, "-m", "pip", "install", "google-translate-py"])
    from google_translate_py import Translator  # type: ignore

import yt_dlp
import whisper
from docx import Document

# Premium Color Scheme (SaaS Standard)
COLORS = {
    "bg_primary": "#0B0F19",      # Deep navy background
    "bg_secondary": "#121826",    # Secondary background
    "bg_card": "#1A1F2E",         # Card background
    "accent_primary": "#00C2FF",  # Electric cyan
    "accent_secondary": "#7C3AED", # Purple accent
    "accent_success": "#10B981",  # Green for success
    "accent_error": "#EF4444",    # Red for errors
    "text_primary": "#FFFFFF",    # White text
    "text_secondary": "#A0AEC0",  # Light gray text
    "text_tertiary": "#6B7280",   # Muted gray
    "border": "#2D3748",          # Border color
    "hover": "#1E293B",           # Hover state
}

# Supported Languages for Transcription & Translation
LANGUAGES = {
    "auto": "Auto Detect",
    "en": "English",
    "tw": "Twi",
    "ha": "Hausa",
    "fr": "French",
    "es": "Spanish",
    "ar": "Arabic",
    "zh": "Chinese",
    "hi": "Hindi",
    "pt": "Portuguese",
    "ru": "Russian",
    "ja": "Japanese",
    "ko": "Korean",
    "de": "German",
    "it": "Italian",
    "pl": "Polish",
    "nl": "Dutch",
    "tr": "Turkish",
    "vi": "Vietnamese",
    "th": "Thai",
}


class YouTubeDownloaderPro:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Downloader Pro")
        
        # Variables
        self.url_var = tk.StringVar()
        self.path_var = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "Downloads"))
        self.mode_var = tk.StringVar(value="video")
        self.model_var = tk.StringVar(value="tiny")
        self.start_time_var = tk.StringVar()
        self.end_time_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready")
        
        # Language & Translation Variables
        self.transcribe_mode_var = tk.StringVar(value="transcribe")  # transcribe, translate_en, translate_custom
        self.source_lang_var = tk.StringVar(value="auto")
        self.target_lang_var = tk.StringVar(value="en")
        self.auto_detect_var = tk.BooleanVar(value=True)
        self.is_processing = False
        
        # Build UI
        self.build_ui()
        self.setup_drag_drop()
    
    def build_ui(self):
        """Build modern premium UI"""
        # Main container with scroll
        main_frame = ctk.CTkScrollableFrame(
            self.root,
            fg_color=COLORS["bg_primary"],
            scrollbar_button_color=COLORS["accent_primary"],
            scrollbar_button_hover_color=COLORS["accent_secondary"]
        )
        main_frame.pack(fill="both", expand=True, padx=0, pady=0)
        
        # ===== HEADER SECTION =====
        self.build_header(main_frame)
        
        # ===== URL INPUT CARD =====
        self.build_url_section(main_frame)
        
        # ===== SAVE FOLDER CARD =====
        self.build_folder_section(main_frame)
        
        # ===== ACTION SELECTION CARD =====
        self.build_action_section(main_frame)
        
        # ===== TRIMMING CARD =====
        self.build_trimming_section(main_frame)
        
        # ===== TRANSCRIPTION SETTINGS CARD =====
        self.build_transcription_section(main_frame)
        
        # ===== LANGUAGE & TRANSLATION CARD =====
        self.build_language_section(main_frame)
        
        # ===== PROGRESS CARD =====
        self.build_progress_section(main_frame)
        
        # ===== ACTION BUTTON =====
        self.build_action_button(main_frame)
        
        # ===== STATUS LOG CARD =====
        self.build_status_log(main_frame)
        
        # ===== STATUS BAR =====
        self.build_status_bar(main_frame)
    
    def build_header(self, parent):
        """Build header with title and subtitle"""
        header_frame = ctk.CTkFrame(parent, fg_color="transparent")
        header_frame.pack(fill="x", padx=40, pady=(40, 30))
        
        # Title with gradient effect simulation
        title = ctk.CTkLabel(
            header_frame,
            text="▶ YouTube Downloader Pro",
            font=("SF Pro Display", 32, "bold"),
            text_color=COLORS["accent_primary"]
        )
        title.pack(anchor="w", pady=(0, 5))
        
        # Subtitle
        subtitle = ctk.CTkLabel(
            header_frame,
            text="Professional Video & Audio Processing • Premium Quality Downloads",
            font=("SF Pro Display", 13),
            text_color=COLORS["text_secondary"]
        )
        subtitle.pack(anchor="w")
    
    def build_url_section(self, parent):
        """Build URL input card"""
        card = self.create_card(parent, "YouTube URL")
        
        input_frame = ctk.CTkFrame(card, fg_color="transparent")
        input_frame.pack(fill="x", padx=0, pady=0)
        
        # URL Entry with placeholder
        self.url_entry = ctk.CTkEntry(
            input_frame,
            textvariable=self.url_var,
            placeholder_text="🔗 Paste YouTube URL here...",
            height=50,
            font=("SF Pro Display", 12),
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["accent_primary"],
            border_width=1,
            text_color=COLORS["text_primary"],
            placeholder_text_color=COLORS["text_tertiary"]
        )
        self.url_entry.pack(fill="x", ipady=10)
        
        # Bind focus effects
        self.url_entry.bind("<FocusIn>", lambda e: self.on_entry_focus_in(self.url_entry))
        self.url_entry.bind("<FocusOut>", lambda e: self.on_entry_focus_out(self.url_entry))
    
    def build_folder_section(self, parent):
        """Build folder selection card"""
        card = self.create_card(parent, "Save Location")
        
        folder_frame = ctk.CTkFrame(card, fg_color="transparent")
        folder_frame.pack(fill="x", padx=0, pady=0)
        
        # Folder path entry
        self.folder_entry = ctk.CTkEntry(
            folder_frame,
            textvariable=self.path_var,
            height=45,
            font=("SF Pro Display", 11),
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["text_tertiary"],
            border_width=1,
            text_color=COLORS["text_primary"]
        )
        self.folder_entry.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # Browse button with modern styling
        browse_btn = ctk.CTkButton(
            folder_frame,
            text="📁 Browse",
            command=self.choose_folder,
            font=("SF Pro Display", 11, "bold"),
            fg_color=COLORS["accent_secondary"],
            hover_color="#6D28D9",
            text_color=COLORS["text_primary"],
            corner_radius=8,
            height=45,
            width=120
        )
        browse_btn.pack(side="right")
    
    def build_action_section(self, parent):
        """Build action selection with modern segmented control"""
        card = self.create_card(parent, "Select Action")
        
        action_frame = ctk.CTkFrame(card, fg_color="transparent")
        action_frame.pack(fill="x", padx=0, pady=0)
        
        actions = [
            ("🎬 Video MP4", "video"),
            ("🎵 Audio MP3", "audio"),
            ("🖼️ Thumbnail", "thumbnail"),
            ("📝 Transcribe", "transcribe")
        ]
        
        for text, value in actions:
            btn = ctk.CTkButton(
                action_frame,
                text=text,
                command=lambda v=value: self.mode_var.set(v),
                font=("SF Pro Display", 11, "bold"),
                fg_color=COLORS["bg_secondary"],
                hover_color=COLORS["accent_primary"],
                text_color=COLORS["text_secondary"],
                corner_radius=8,
                height=40,
                border_width=2,
                border_color=COLORS["border"]
            )
            btn.pack(side="left", fill="both", expand=True, padx=5)
            
            # Update button appearance on mode change
            self.mode_var.trace("w", lambda *args, btn=btn, val=value: self.update_action_button(btn, val))
    
    def update_action_button(self, btn, value):
        """Update action button appearance"""
        if self.mode_var.get() == value:
            btn.configure(
                fg_color=COLORS["accent_primary"],
                text_color=COLORS["bg_primary"],
                border_color=COLORS["accent_primary"]
            )
        else:
            btn.configure(
                fg_color=COLORS["bg_secondary"],
                text_color=COLORS["text_secondary"],
                border_color=COLORS["border"]
            )
    
    def build_trimming_section(self, parent):
        """Build video trimming card"""
        card = self.create_card(parent, "Video Trimming (Optional)")
        
        trim_frame = ctk.CTkFrame(card, fg_color="transparent")
        trim_frame.pack(fill="x", padx=0, pady=0)
        
        # Start time
        start_label = ctk.CTkLabel(
            trim_frame,
            text="Start Time",
            font=("SF Pro Display", 10, "bold"),
            text_color=COLORS["text_primary"]
        )
        start_label.pack(side="left", padx=(0, 10))
        
        self.start_entry = ctk.CTkEntry(
            trim_frame,
            textvariable=self.start_time_var,
            placeholder_text="00:00:00",
            height=40,
            font=("SF Pro Display", 11),
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["text_tertiary"],
            border_width=1,
            text_color=COLORS["text_primary"],
            width=120
        )
        self.start_entry.pack(side="left", padx=(0, 20))
        
        # End time
        end_label = ctk.CTkLabel(
            trim_frame,
            text="End Time",
            font=("SF Pro Display", 10, "bold"),
            text_color=COLORS["text_primary"]
        )
        end_label.pack(side="left", padx=(0, 10))
        
        self.end_entry = ctk.CTkEntry(
            trim_frame,
            textvariable=self.end_time_var,
            placeholder_text="00:01:00",
            height=40,
            font=("SF Pro Display", 11),
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["text_tertiary"],
            border_width=1,
            text_color=COLORS["text_primary"],
            width=120
        )
        self.end_entry.pack(side="left", padx=(0, 10))
        
        # Format hint
        hint = ctk.CTkLabel(
            trim_frame,
            text="Format: HH:MM:SS",
            font=("SF Pro Display", 9),
            text_color=COLORS["text_tertiary"]
        )
        hint.pack(side="left", padx=20)
    
    def build_transcription_section(self, parent):
        """Build transcription model settings card"""
        card = self.create_card(parent, "Transcription Model")
        
        settings_frame = ctk.CTkFrame(card, fg_color="transparent")
        settings_frame.pack(fill="x", padx=0, pady=0)
        
        # Model selection
        model_label = ctk.CTkLabel(
            settings_frame,
            text="Whisper Model",
            font=("SF Pro Display", 10, "bold"),
            text_color=COLORS["text_primary"]
        )
        model_label.pack(side="left", padx=(0, 10))
        
        self.model_combo = ctk.CTkComboBox(
            settings_frame,
            variable=self.model_var,
            values=["tiny", "base", "small"],
            font=("SF Pro Display", 11),
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["text_tertiary"],
            border_width=1,
            text_color=COLORS["text_primary"],
            dropdown_fg_color=COLORS["bg_card"],
            dropdown_text_color=COLORS["text_primary"],
            width=140,
            height=40
        )
        self.model_combo.pack(side="left", padx=(0, 20))
        
        # Helper text
        hint = ctk.CTkLabel(
            settings_frame,
            text="💡 tiny=fast, base=balanced, small=accurate",
            font=("SF Pro Display", 9),
            text_color=COLORS["text_tertiary"]
        )
        hint.pack(side="left")
    
    def build_language_section(self, parent):
        """Build advanced language & translation card"""
        card = self.create_card(parent, "Language & Translation Output")
        
        # Mode selection
        mode_frame = ctk.CTkFrame(card, fg_color="transparent")
        mode_frame.pack(fill="x", padx=0, pady=(0, 20))
        
        mode_label = ctk.CTkLabel(
            mode_frame,
            text="Output Mode",
            font=("SF Pro Display", 10, "bold"),
            text_color=COLORS["text_primary"]
        )
        mode_label.pack(anchor="w", pady=(0, 10))
        
        # Mode buttons
        mode_buttons_frame = ctk.CTkFrame(mode_frame, fg_color="transparent")
        mode_buttons_frame.pack(fill="x")
        
        modes = [
            ("📝 Transcribe Original", "transcribe"),
            ("🌐 Translate to English", "translate_en"),
            ("🔄 Translate to Language", "translate_custom")
        ]
        
        for text, value in modes:
            btn = ctk.CTkButton(
                mode_buttons_frame,
                text=text,
                command=lambda v=value: self.transcribe_mode_var.set(v),
                font=("SF Pro Display", 10, "bold"),
                fg_color=COLORS["bg_secondary"],
                hover_color=COLORS["accent_primary"],
                text_color=COLORS["text_secondary"],
                corner_radius=8,
                height=35,
                border_width=2,
                border_color=COLORS["border"]
            )
            btn.pack(side="left", fill="both", expand=True, padx=3)
            
            # Update button appearance on mode change
            self.transcribe_mode_var.trace("w", lambda *args, btn=btn, val=value: self.update_mode_button(btn, val))
        
        # Divider
        divider = ctk.CTkFrame(card, fg_color=COLORS["border"], height=1)
        divider.pack(fill="x", pady=15)
        
        # Source language section
        source_frame = ctk.CTkFrame(card, fg_color="transparent")
        source_frame.pack(fill="x", padx=0, pady=(0, 15))
        
        source_label = ctk.CTkLabel(
            source_frame,
            text="Source Language (Audio Detected)",
            font=("SF Pro Display", 10, "bold"),
            text_color=COLORS["text_primary"]
        )
        source_label.pack(anchor="w", pady=(0, 8))
        
        source_input_frame = ctk.CTkFrame(source_frame, fg_color="transparent")
        source_input_frame.pack(fill="x")
        
        # Auto-detect toggle
        self.auto_detect_switch = ctk.CTkSwitch(
            source_input_frame,
            text="Auto Detect Language",
            variable=self.auto_detect_var,
            font=("SF Pro Display", 10),
            fg_color=COLORS["accent_primary"],
            progress_color=COLORS["accent_primary"],
            text_color=COLORS["text_primary"],
            onvalue=True,
            offvalue=False,
            command=self.update_language_ui
        )
        self.auto_detect_switch.pack(side="left", padx=(0, 20))
        
        # Source language dropdown
        self.source_lang_combo = ctk.CTkComboBox(
            source_input_frame,
            variable=self.source_lang_var,
            values=list(LANGUAGES.values()),
            font=("SF Pro Display", 10),
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["text_tertiary"],
            border_width=1,
            text_color=COLORS["text_primary"],
            dropdown_fg_color=COLORS["bg_card"],
            dropdown_text_color=COLORS["text_primary"],
            width=150,
            height=35
        )
        self.source_lang_combo.pack(side="left")
        
        # Target language section
        target_frame = ctk.CTkFrame(card, fg_color="transparent")
        target_frame.pack(fill="x", padx=0, pady=(0, 15))
        
        target_label = ctk.CTkLabel(
            target_frame,
            text="Target Language (Output)",
            font=("SF Pro Display", 10, "bold"),
            text_color=COLORS["text_primary"]
        )
        target_label.pack(anchor="w", pady=(0, 8))
        
        # Target language dropdown
        self.target_lang_combo = ctk.CTkComboBox(
            target_frame,
            variable=self.target_lang_var,
            values=list(LANGUAGES.values()),
            font=("SF Pro Display", 10),
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["text_tertiary"],
            border_width=1,
            text_color=COLORS["text_primary"],
            dropdown_fg_color=COLORS["bg_card"],
            dropdown_text_color=COLORS["text_primary"],
            width=150,
            height=35
        )
        self.target_lang_combo.pack(side="left")
        
        # Helper text
        helper = ctk.CTkLabel(
            target_frame,
            text="💡 Translation quality depends on model and language support",
            font=("SF Pro Display", 8),
            text_color=COLORS["text_tertiary"]
        )
        helper.pack(side="left", padx=(20, 0))
        
        # Output summary
        summary_frame = ctk.CTkFrame(card, fg_color=COLORS["bg_secondary"], corner_radius=8)
        summary_frame.pack(fill="x", pady=(15, 0))
        
        self.language_summary = ctk.CTkLabel(
            summary_frame,
            text="📊 Output: Original language → Will be determined when audio is processed",
            font=("SF Pro Display", 9),
            text_color=COLORS["accent_primary"],
            wraplength=600
        )
        self.language_summary.pack(padx=12, pady=10, anchor="w")
    
    def update_mode_button(self, btn, value):
        """Update mode button appearance"""
        if self.transcribe_mode_var.get() == value:
            btn.configure(
                fg_color=COLORS["accent_primary"],
                text_color=COLORS["bg_primary"],
                border_color=COLORS["accent_primary"]
            )
        else:
            btn.configure(
                fg_color=COLORS["bg_secondary"],
                text_color=COLORS["text_secondary"],
                border_color=COLORS["border"]
            )
    
    def update_language_ui(self):
        """Update language UI based on auto-detect"""
        if self.auto_detect_var.get():
            self.source_lang_combo.configure(state="disabled")
        else:
            self.source_lang_combo.configure(state="normal")
    
    def build_progress_section(self, parent):
        """Build progress tracking card"""
        card = self.create_card(parent, "Download Progress")
        
        # Progress bar
        self.progress = ctk.CTkProgressBar(
            card,
            fg_color=COLORS["bg_secondary"],
            progress_color=COLORS["accent_primary"],
            height=8,
            corner_radius=4
        )
        self.progress.set(0)
        self.progress.pack(fill="x", padx=0, pady=(0, 15))
        
        # Progress text
        progress_text_frame = ctk.CTkFrame(card, fg_color="transparent")
        progress_text_frame.pack(fill="x")
        
        self.percent_label = ctk.CTkLabel(
            progress_text_frame,
            text="0%",
            font=("SF Pro Display", 12, "bold"),
            text_color=COLORS["accent_primary"]
        )
        self.percent_label.pack(side="left")
        
        self.status_progress = ctk.CTkLabel(
            progress_text_frame,
            text="Ready to download",
            font=("SF Pro Display", 10),
            text_color=COLORS["text_secondary"]
        )
        self.status_progress.pack(side="right")
    
    def build_action_button(self, parent):
        """Build main CTA button"""
        button_frame = ctk.CTkFrame(parent, fg_color="transparent")
        button_frame.pack(fill="x", padx=40, pady=30)
        
        self.start_btn = ctk.CTkButton(
            button_frame,
            text="▶ START DOWNLOAD",
            command=self.start_task,
            font=("SF Pro Display", 14, "bold"),
            fg_color=COLORS["accent_primary"],
            hover_color="#00A8D8",
            text_color=COLORS["bg_primary"],
            corner_radius=12,
            height=55,
            cursor="hand2"
        )
        self.start_btn.pack(fill="x")
    
    def build_status_log(self, parent):
        """Build status log card"""
        card = self.create_card(parent, "Status Log")
        
        # Text widget with styling
        self.status_box = tk.Text(
            card,
            height=10,
            font=("Menlo", 10),
            bg=COLORS["bg_secondary"],
            fg=COLORS["text_primary"],
            insertbackground=COLORS["accent_primary"],
            relief="flat",
            borderwidth=0,
            wrap="word",
            state="disabled"
        )
        self.status_box.pack(fill="both", expand=True, padx=0, pady=0)
        
        # Scrollbar
        scrollbar = ctk.CTkScrollbar(card, command=self.status_box.yview)
        scrollbar.pack(side="right", fill="y", padx=(5, 0))
        self.status_box.config(yscrollcommand=scrollbar.set)
    
    def build_status_bar(self, parent):
        """Build status bar"""
        status_frame = ctk.CTkFrame(parent, fg_color=COLORS["bg_secondary"], corner_radius=0)
        status_frame.pack(fill="x", padx=0, pady=(20, 0))
        
        self.status_label = ctk.CTkLabel(
            status_frame,
            textvariable=self.status_var,
            font=("SF Pro Display", 10),
            text_color=COLORS["text_secondary"]
        )
        self.status_label.pack(padx=40, pady=12, anchor="w")
    
    def create_card(self, parent, title):
        """Create a styled card component"""
        # Card container
        card = ctk.CTkFrame(
            parent,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"]
        )
        card.pack(fill="x", padx=40, pady=15)
        
        # Card title
        title_label = ctk.CTkLabel(
            card,
            text=title,
            font=("SF Pro Display", 12, "bold"),
            text_color=COLORS["text_primary"]
        )
        title_label.pack(anchor="w", padx=20, pady=(20, 15))
        
        # Content frame
        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="x", padx=20, pady=(0, 20))
        
        return content
    
    def on_entry_focus_in(self, entry):
        """Enhance entry on focus"""
        entry.configure(border_color=COLORS["accent_primary"], border_width=2)
    
    def on_entry_focus_out(self, entry):
        """Reset entry on focus out"""
        entry.configure(border_color=COLORS["accent_primary"], border_width=1)
    
    def setup_drag_drop(self):
        """Setup drag and drop for URL"""
        try:
            from tkinterdnd2 import DND_FILES, DND_TEXT  # type: ignore
            self.url_entry.drop_target_register(DND_TEXT)
            self.url_entry.dnd_bind('<<Drop>>', self.drop_handler)
        except:
            pass  # Drag and drop optional
    
    def drop_handler(self, event):
        """Handle dropped content"""
        if event.data:
            self.url_var.set(event.data.strip())
    
    def choose_folder(self):
        """Open folder dialog"""
        folder = filedialog.askdirectory()
        if folder:
            self.path_var.set(folder)
    
    def clean_url(self, url):
        """Clean and validate URL"""
        import re
        
        # Remove extra spaces and fix common typos
        url = url.strip()
        url = re.sub(r'\s+', '', url)  # Remove all spaces
        
        # Fix common typos
        url = url.replace('ww.', 'www.')
        url = url.replace('youtu.be/', 'youtube.com/watch?v=')
        
        # Ensure https
        if url.startswith('http://'):
            url = url.replace('http://', 'https://')
        elif not url.startswith('https://'):
            url = 'https://' + url
            
        return url
    
    def validate_youtube_url(self, url):
        """Validate YouTube URL format"""
        import re
        
        # YouTube URL patterns
        patterns = [
            r'(?:https?://)?(?:www\.)?youtube\.com/watch\?v=([a-zA-Z0-9_-]{11})',
            r'(?:https?://)?youtu\.be/([a-zA-Z0-9_-]{11})',
            r'(?:https?://)?(?:www\.)?youtube\.com/embed/([a-zA-Z0-9_-]{11})',
            r'(?:https?://)?(?:www\.)?youtube\.com/v/([a-zA-Z0-9_-]{11})'
        ]
        
        for pattern in patterns:
            if re.match(pattern, url):
                return True
        return False
    
    def log(self, message):
        """Add message to log"""
        self.status_box.config(state="normal")
        self.status_box.insert("end", message + "\n")
        self.status_box.see("end")
        self.status_box.config(state="disabled")
    
    def update_progress(self, value, message=""):
        """Update progress bar"""
        self.progress.set(value / 100)
        self.percent_label.configure(text=f"{int(value)}%")
        if message:
            self.status_progress.configure(text=message)
    
    def progress_hook(self, d):
        """yt-dlp progress hook"""
        if d["status"] == "downloading":
            downloaded = d.get("downloaded_bytes", 0)
            total = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
            
            if total:
                percent = int(downloaded * 100 / total)
                self.update_progress(percent, "Downloading...")
                self.status_var.set(f"Downloading... {percent}%")
        
        elif d["status"] == "finished":
            self.update_progress(100, "Processing...")
            self.status_var.set("Processing file...")
    
    def start_task(self):
        """Validate and start task"""
        url = self.url_var.get().strip()
        save_path = self.path_var.get().strip()
        mode = self.mode_var.get()
        start_time = self.start_time_var.get().strip()
        end_time = self.end_time_var.get().strip()
        
        # Clean and validate URL
        url = self.clean_url(url)
        self.url_var.set(url)  # Update the entry field with cleaned URL
        
        if not url:
            self.show_toast("Error: Please enter a YouTube URL", "error")
            return
        
        if not self.validate_youtube_url(url):
            self.show_toast("Error: Invalid YouTube URL format", "error")
            return
        
        if not os.path.exists(save_path):
            self.show_toast("Error: Save folder does not exist", "error")
            return
        
        if mode != "video" and (start_time or end_time):
            self.show_toast("Error: Trimming only works with Video mode", "error")
            return
        
        if start_time and not end_time:
            self.show_toast("Error: Please enter end time", "error")
            return
        
        if end_time and not start_time:
            self.show_toast("Error: Please enter start time", "error")
            return
        
        # Reset UI
        self.is_processing = True
        self.start_btn.configure(state="disabled")
        self.update_progress(0)
        self.status_box.config(state="normal")
        self.status_box.delete("1.0", "end")
        self.status_box.config(state="disabled")
        
        # Run task in background
        thread = threading.Thread(
            target=self.run_task,
            args=(url, save_path, mode, start_time, end_time),
            daemon=True
        )
        thread.start()
    
    def run_task(self, url, save_path, mode, start_time, end_time):
        """Execute download task"""
        try:
            self.log(f"URL: {url}")
            self.log(f"Mode: {mode.upper()}")
            self.log(f"Save Location: {save_path}")
            self.log("=" * 60)
            
            if mode == "video":
                self.download_video(url, save_path, start_time, end_time)
            elif mode == "audio":
                self.download_audio(url, save_path)
            elif mode == "thumbnail":
                self.download_thumbnail(url, save_path)
            elif mode == "transcribe":
                self.transcribe_video(url, save_path)
            
            self.update_progress(100, "Completed!")
            self.status_var.set("✅ Completed Successfully")
            self.log("=" * 60)
            self.log("Task completed successfully!")
            self.show_toast("Download completed successfully!", "success")
        
        except Exception as e:
            self.status_var.set("❌ Failed")
            self.log(f"Error: {str(e)}")
            self.show_toast(f"Error: {str(e)}", "error")
        
        finally:
            self.is_processing = False
            self.start_btn.configure(state="normal")
    
    def download_video(self, url, save_path, start_time, end_time):
        """Download video"""
        self.status_var.set("Downloading video...")
        self.log("Downloading video...")
        
        ydl_opts = {
            "outtmpl": os.path.join(save_path, "%(title)s.%(ext)s"),
            "format": "bestvideo+bestaudio/best",
            "merge_output_format": "mp4",
            "progress_hooks": [self.progress_hook],
            "noplaylist": True,
            "quiet": True,
            "socket_timeout": 30,
            "retries": 3,
            "fragment_retries": 3,
            "extractor_args": {
                "youtube": {
                    "player_client": ["web", "ios", "android"],
                    "player_skip": ["js"],
                    "skip": ["translated_subs"],
                }
            },
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            downloaded_file = ydl.prepare_filename(info)
            downloaded_file = os.path.splitext(downloaded_file)[0] + ".mp4"
        
        self.log(f"✓ Video saved: {os.path.basename(downloaded_file)}")
        
        if start_time and end_time:
            self.trim_video(downloaded_file, start_time, end_time)
    
    def download_audio(self, url, save_path):
        """Download audio as MP3"""
        self.status_var.set("Downloading audio...")
        self.log("Downloading audio as MP3...")
        
        ydl_opts = {
            "outtmpl": os.path.join(save_path, "%(title)s.%(ext)s"),
            "format": "bestaudio/best",
            "progress_hooks": [self.progress_hook],
            "noplaylist": True,
            "quiet": True,
            "socket_timeout": 30,
            "retries": 3,
            "fragment_retries": 3,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
            "extractor_args": {
                "youtube": {
                    "player_client": ["web", "ios", "android"],
                    "player_skip": ["js"],
                    "skip": ["translated_subs"],
                }
            },
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.extract_info(url, download=True)
        
        self.log("✓ Audio downloaded successfully")
    
    def download_thumbnail(self, url, save_path):
        """Download thumbnail"""
        self.status_var.set("Downloading thumbnail...")
        self.log("Downloading thumbnail...")
        
        ydl_opts = {
            "outtmpl": os.path.join(save_path, "%(title)s.%(ext)s"),
            "skip_download": True,
            "writethumbnail": True,
            "quiet": True,
            "noplaylist": True,
            "socket_timeout": 30,
            "retries": 3,
            "fragment_retries": 3,
            "postprocessors": [
                {
                    "key": "FFmpegThumbnailsConvertor",
                    "format": "jpg",
                }
            ],
            "extractor_args": {
                "youtube": {
                    "player_client": ["web", "ios", "android"],
                    "player_skip": ["js"],
                    "skip": ["translated_subs"],
                }
            },
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.extract_info(url, download=True)
        
        self.log("✓ Thumbnail downloaded successfully")
    
    def transcribe_video(self, url, save_path):
        """Transcribe video audio with language support"""
        self.status_var.set("Downloading audio for transcription...")
        self.log("Downloading audio for transcription...")
        
        ydl_opts = {
            "outtmpl": os.path.join(save_path, "%(title)s.%(ext)s"),
            "format": "bestaudio/best",
            "quiet": True,
            "noplaylist": True,
            "progress_hooks": [self.progress_hook],
            "socket_timeout": 30,
            "retries": 3,
            "fragment_retries": 3,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
            "extractor_args": {
                "youtube": {
                    "player_client": ["web", "ios", "android"],
                    "player_skip": ["js"],
                    "skip": ["translated_subs"],
                }
            },
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = self.safe_filename(info.get("title", "transcription"))
            original_file = ydl.prepare_filename(info)
            audio_file = os.path.splitext(original_file)[0] + ".mp3"
        
        self.log(f"Audio ready for transcription")
        
        selected_model = self.model_var.get()
        self.status_var.set(f"Loading Whisper {selected_model} model...")
        self.log(f"Loading Whisper model: {selected_model}...")
        
        model = whisper.load_model(selected_model)
        
        # Determine task based on mode
        transcribe_mode = self.transcribe_mode_var.get()
        
        # For original language transcription
        self.status_var.set("Transcribing audio...")
        self.log(f"Transcribing audio...")
        
        result = model.transcribe(audio_file, verbose=False)
        
        # Get detected language
        detected_lang = result.get("language", "en")
        detected_lang_name = LANGUAGES.get(detected_lang, "Unknown")
        
        original_text = result["text"]
        output_text = original_text
        output_lang = detected_lang
        
        # Handle different transcription modes
        if transcribe_mode == "transcribe":
            # Keep original language
            self.log(f"✓ Detected language: {detected_lang_name}")
            self.language_summary.configure(
                text=f"📊 Output: {detected_lang_name} → {detected_lang_name} (Original Language)"
            )
        
        elif transcribe_mode == "translate_en":
            # Translate to English using Whisper
            self.status_var.set("Translating to English...")
            self.log("Translating to English...")
            
            result_en = model.transcribe(audio_file, task="translate", verbose=False)
            output_text = result_en["text"]
            output_lang = "en"
            
            self.log(f"✓ Detected language: {detected_lang_name}")
            self.language_summary.configure(
                text=f"📊 Output: {detected_lang_name} → English (Translated by Whisper)"
            )
        
        elif transcribe_mode == "translate_custom":
            # Translate to custom language
            target_lang_name = self.target_lang_combo.get()
            target_lang_code = [k for k, v in LANGUAGES.items() if v == target_lang_name][0]
            
            self.status_var.set(f"Translating to {target_lang_name}...")
            self.log(f"Translating to {target_lang_name}...")
            
            # First translate to English via Whisper
            result_en = model.transcribe(audio_file, task="translate", verbose=False)
            english_text = result_en["text"]
            
            # Then translate to target language
            if target_lang_code != "en":
                output_text = self.translate_text(english_text, "en", target_lang_code)
            else:
                output_text = english_text
            
            output_lang = target_lang_code
            self.log(f"✓ Detected language: {detected_lang_name}")
            self.language_summary.configure(
                text=f"📊 Output: {detected_lang_name} → {target_lang_name} (Translated)"
            )
        
        # Save outputs
        txt_file = os.path.join(save_path, f"{title}_transcript.txt")
        docx_file = os.path.join(save_path, f"{title}_transcript.docx")
        srt_file = os.path.join(save_path, f"{title}_subtitles.srt")
        
        self.save_txt(output_text, txt_file)
        self.save_docx(title, output_text, docx_file)
        self.save_srt(result["segments"], srt_file)
        
        self.log(f"✓ TXT transcript saved")
        self.log(f"✓ DOCX transcript saved")
        self.log(f"✓ SRT subtitles saved")
    
    def save_txt(self, text, filepath):
        """Save text file"""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(text)
    
    def save_docx(self, title, text, filepath):
        """Save DOCX file"""
        doc = Document()
        doc.add_heading(title, level=1)
        doc.add_paragraph(text)
        doc.save(filepath)
    
    def save_srt(self, segments, filepath):
        """Save SRT subtitle file"""
        with open(filepath, "w", encoding="utf-8") as f:
            for i, segment in enumerate(segments, start=1):
                start = self.format_srt_time(segment["start"])
                end = self.format_srt_time(segment["end"])
                text = segment["text"].strip()
                
                f.write(f"{i}\n")
                f.write(f"{start} --> {end}\n")
                f.write(f"{text}\n\n")
    
    def translate_text(self, text, source_lang, target_lang):
        """Translate text using Google Translate API"""
        try:
            self.log(f"Translating text ({source_lang} → {target_lang})...")
            translator = Translator()
            result = translator.translate(text, source_lang, target_lang)
            return result.get("translated", text)
        except Exception as e:
            self.log(f"⚠️ Translation failed: {str(e)}")
            self.log("Returning original text...")
            return text
    
    def format_srt_time(self, seconds):
        """Format time for SRT"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds - int(seconds)) * 1000)
        
        return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"
    
    def trim_video(self, input_file, start_time, end_time):
        """Trim video"""
        if not os.path.exists(input_file):
            self.log("Could not find downloaded video for trimming.")
            return
        
        folder = os.path.dirname(input_file)
        filename = os.path.basename(input_file)
        name, ext = os.path.splitext(filename)
        
        output_file = os.path.join(folder, f"{name}_trimmed{ext}")
        
        self.status_var.set("Trimming video...")
        self.log(f"Trimming video from {start_time} to {end_time}...")
        
        command = [
            "ffmpeg",
            "-y",
            "-i", input_file,
            "-ss", start_time,
            "-to", end_time,
            "-c", "copy",
            output_file
        ]
        
        subprocess.run(command, check=True, capture_output=True)
        
        self.log(f"✓ Trimmed video saved: {os.path.basename(output_file)}")
    
    def show_toast(self, message, toast_type="info"):
        """Show toast notification"""
        # This creates a visual feedback in the status bar
        if toast_type == "error":
            self.status_var.set(f"❌ {message}")
        elif toast_type == "success":
            self.status_var.set(f"✅ {message}")
        else:
            self.status_var.set(f"ℹ️ {message}")

if __name__ == "__main__":
    # Create CustomTkinter root window with premium dark theme
    root = ctk.CTk()
    root.geometry("1200x900")
    
    # Set appearance
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")
    
    app = YouTubeDownloaderPro(root)
    root.mainloop()