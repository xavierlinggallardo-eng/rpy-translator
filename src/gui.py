__all__ = ["TranslatorGUI", "run_gui"]


import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from typing import Optional, Dict, Callable

from config_manager import ConfigManager, Config
from translation_engines import get_engine, get_all_engines, TranslationEngine
from translator_core import TranslatorCore, TranslationProgress


class TranslatorGUI:
    """Main GUI for the RPY Translator application."""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("RPY Translator")
        self.root.geometry("1200x800")
        
        self.config_manager = ConfigManager()
        self.config = self.config_manager.get()
        
        self.translator: Optional[TranslatorCore] = None
        self.current_file: Optional[str] = None
        self._translation_in_progress = False
        self._cancel_requested = False
        
        self._setup_ui()
        self._setup_menu()
        
        # Initialize with mock engine by default
        self.engine = get_engine("mock")
        self._on_engine_changed()
    
    def _setup_ui(self) -> None:
        """Set up the main UI components."""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # Top toolbar
        toolbar = ttk.Frame(main_frame)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        
        ttk.Button(toolbar, text="Open RPY File", command=self._open_file).pack(side="left", padx=5)
        ttk.Button(toolbar, text="Save Translations", command=self._save_translations).pack(side="left", padx=5)
        ttk.Button(toolbar, text="Export", command=self._export_translations).pack(side="left", padx=5)
        
        ttk.Separator(toolbar, orient="vertical").pack(side="left", fill="y", padx=10)
        
        ttk.Label(toolbar, text="Engine:").pack(side="left", padx=5)
        self.engine_var = tk.StringVar(value=self.config.engine)
        self.engine_combo = ttk.Combobox(toolbar, textvariable=self.engine_var, state="readonly", width=20)
        self.engine_combo['values'] = ["mock", "libre", "argos"]
        self.engine_combo.pack(side="left", padx=5)
        self.engine_combo.bind("<<ComboboxSelected>>", lambda e: self._on_engine_changed())
        
        ttk.Separator(toolbar, orient="vertical").pack(side="left", fill="y", padx=10)
        
        ttk.Label(toolbar, text="Target:").pack(side="left", padx=5)
        self.target_lang_var = tk.StringVar(value=self.config.target_lang)
        self.target_lang_combo = ttk.Combobox(toolbar, textvariable=self.target_lang_var, state="readonly", width=10)
        self.target_lang_combo['values'] = ["es", "fr", "de", "it", "pt", "ru", "ja", "zh", "ko"]
        self.target_lang_combo.pack(side="left", padx=5)
        
        ttk.Separator(toolbar, orient="vertical").pack(side="left", fill="y", padx=10)
        
        self.translate_btn = ttk.Button(toolbar, text="Translate All", command=self._translate_all)
        self.translate_btn.pack(side="left", padx=5)
        
        self.cancel_btn = ttk.Button(toolbar, text="Cancel", command=self._cancel_translation, state="disabled")
        self.cancel_btn.pack(side="left", padx=5)
        
        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode='determinate')
        self.progress.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        
        self.progress_label = ttk.Label(main_frame, text="Ready")
        self.progress_label.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        
        # Split view: Source | Translation
        self.split_frame = ttk.PanedWindow(main_frame, orient="horizontal")
        self.split_frame.grid(row=3, column=0, sticky="nsew")
        
        main_frame.rowconfigure(3, weight=1)
        main_frame.columnconfigure(0, weight=1)
        
        # Source text area
        source_frame = ttk.LabelFrame(main_frame, text="Original Text", padding="5")
        self.split_frame.add(source_frame, weight=1)
        
        self.source_text = scrolledtext.ScrolledText(source_frame, wrap=tk.WORD, height=20)
        self.source_text.pack(fill="both", expand=True)
        self.source_text.config(state="disabled")
        
        # Translation text area
        trans_frame = ttk.LabelFrame(main_frame, text="Translation", padding="5")
        self.split_frame.add(trans_frame, weight=1)
        
        self.trans_text = scrolledtext.ScrolledText(trans_frame, wrap=tk.WORD, height=20)
        self.trans_text.pack(fill="both", expand=True)
        
        # Status bar
        self.status_bar = ttk.Label(main_frame, text="Ready", relief="sunken", anchor="w")
        self.status_bar.grid(row=4, column=0, sticky="ew", pady=(10, 0))
    
    def _setup_menu(self) -> None:
        """Set up the menu bar."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open RPY File", command=self._open_file, accelerator="Ctrl+O")
        file_menu.add_command(label="Save", command=self._save_translations, accelerator="Ctrl+S")
        file_menu.add_command(label="Export As...", command=self._export_translations)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit, accelerator="Ctrl+Q")
        
        # Translate menu
        translate_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Translate", menu=translate_menu)
        translate_menu.add_command(label="Translate All", command=self._translate_all, accelerator="Ctrl+T")
        translate_menu.add_command(label="Translate Selected", command=self._translate_selected)
        
        # Settings menu
        settings_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Settings", menu=settings_menu)
        settings_menu.add_command(label="Preferences", command=self._show_preferences)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self._show_about)
        
        # Bind keyboard shortcuts
        self.root.bind('<Control-o>', lambda e: self._open_file())
        self.root.bind('<Control-s>', lambda e: self._save_translations())
        self.root.bind('<Control-t>', lambda e: self._translate_all())
        self.root.bind('<Control-q>', lambda e: self.root.quit())
    
    def _open_file(self) -> None:
        """Open an RPY file."""
        filename = filedialog.askopenfilename(
            title="Open RPY File",
            filetypes=[("Ren'Py Files", "*.rpy"), ("All Files", "*.*")]
        )
        
        if not filename:
            return
        
        self.current_file = filename
        self._load_file(filename)
    
    def _load_file(self, filename: str) -> None:
        """Load and parse an RPY file."""
        try:
            # Create translator if needed
            if not self.translator:
                self.translator = TranslatorCore(self.engine, self.config)
            
            # Load file
            segment_count = self.translator.load_file(filename)
            
            # Update UI
            self._display_segments()
            
            self.status_bar.config(text=f"Loaded {segment_count} segments from {os.path.basename(filename)}")
            self.progress_label.config(text=f"Ready to translate {segment_count} segments")
            
            # Add to recent files
            self.config_manager.add_recent_file(filename)
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file: {str(e)}")
    
    def _display_segments(self) -> None:
        """Display segments in the text areas."""
        if not self.translator:
            return
        
        # Clear text areas
        self.source_text.config(state="normal")
        self.source_text.delete("1.0", tk.END)
        self.trans_text.delete("1.0", tk.END)
        
        # Display segments
        for segment in self.translator.segments:
            text = self.translator.get_segment_text(segment.id)
            if text:
                self.source_text.insert(tk.END, f"[{segment.id}]\n")
                self.source_text.insert(tk.END, text + "\n\n")
                
                # Check if already translated
                trans = self.translator.get_translation(segment.id)
                if trans:
                    self.trans_text.insert(tk.END, f"[{segment.id}]\n")
                    self.trans_text.insert(tk.END, trans + "\n\n")
        
        self.source_text.config(state="disabled")
    
    def _on_engine_changed(self) -> None:
        """Handle engine selection change."""
        engine_type = self.engine_var.get()
        
        try:
            self.engine = get_engine(engine_type)
            self.translator = TranslatorCore(self.engine, self.config)
            
            if self.engine.is_available():
                self.status_bar.config(text=f"Using {self.engine.name}")
            else:
                self.status_bar.config(text=f"Warning: {self.engine.name} not available")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to initialize engine: {str(e)}")
    
    def _translate_all(self) -> None:
        """Translate all segments."""
        if not self.translator or not self.translator.segments:
            messagebox.showwarning("Warning", "No file loaded or no segments found")
            return
        
        if self._translation_in_progress:
            return
        
        self._translation_in_progress = True
        self._cancel_requested = False
        
        self.translate_btn.config(state="disabled")
        self.cancel_btn.config(state="normal")
        
        # Update config
        self.config.target_lang = self.target_lang_var.get()
        
        # Start translation in background
        self.root.after(100, self._run_translation)
    
    def _run_translation(self) -> None:
        """Run the translation in the background."""
        try:
            def progress_callback(progress: TranslationProgress):
                self.root.after(0, lambda: self._update_progress(progress))
            
            def cancel_check():
                return self._cancel_requested
            
            translations = self.translator.translate_all(
                progress_callback=progress_callback,
                cancel_check=cancel_check
            )
            
            # Display translations
            self._display_segments()
            
            self.status_bar.config(text=f"Translation complete: {len(translations)} segments")
            self.progress_label.config(text="Translation complete!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Translation failed: {str(e)}")
        
        finally:
            self._translation_in_progress = False
            self.translate_btn.config(state="normal")
            self.cancel_btn.config(state="disabled")
    
    def _update_progress(self, progress: TranslationProgress) -> None:
        """Update progress display."""
        if progress.total_segments > 0:
            percent = (progress.translated_segments / progress.total_segments) * 100
            self.progress['value'] = percent
            self.progress_label.config(
                text=f"Translating: {progress.translated_segments}/{progress.total_segments} ({percent:.1f}%)"
            )
    
    def _cancel_translation(self) -> None:
        """Cancel the current translation."""
        self._cancel_requested = True
        self.cancel_btn.config(state="disabled")
        self.status_bar.config(text="Cancellation requested...")
    
    def _translate_selected(self) -> None:
        """Translate selected text."""
        # Get selected text from source
        try:
            selection = self.source_text.get(tk.SEL_FIRST, tk.SEL_LAST)
        except tk.TclError:
            return
        
        if not selection:
            return
        
        # Translate
        try:
            translated = self.translator.translate_segment("selected", selection)
            
            # Insert at current position in translation text
            self.trans_text.insert(tk.INSERT, translated)
            
        except Exception as e:
            messagebox.showerror("Error", f"Translation failed: {str(e)}")
    
    def _save_translations(self) -> None:
        """Save translations to file."""
        if not self.translator or not self.translator.translations:
            messagebox.showwarning("Warning", "No translations to save")
            return
        
        # Ask for output file
        output_file = filedialog.asksaveasfilename(
            title="Save Translations",
            defaultextension=".rpy",
            filetypes=[("Ren'Py Files", "*.rpy"), ("All Files", "*.*")]
        )
        
        if not output_file:
            return
        
        try:
            self.translator.save_translations(self.current_file, output_file)
            messagebox.showinfo("Success", f"Saved translations to {output_file}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save: {str(e)}")
    
    def _export_translations(self) -> None:
        """Export translations to various formats."""
        if not self.translator or not self.translator.translations:
            messagebox.showwarning("Warning", "No translations to export")
            return
        
        # Ask for format
        format_choice = tk.StringVar(value="json")
        
        # Simple dialog for format selection
        format_dialog = tk.Toplevel(self.root)
        format_dialog.title("Export Format")
        format_dialog.geometry("300x150")
        format_dialog.transient(self.root)
        format_dialog.grab_set()
        
        ttk.Label(format_dialog, text="Select export format:").pack(pady=10)
        
        for fmt in ["json", "csv", "tmx"]:
            rb = ttk.Radiobutton(format_dialog, text=fmt.upper(), variable=format_choice, value=fmt)
            rb.pack(anchor="w", padx=20)
        
        def do_export():
            format_dialog.destroy()
            self._do_export(format_choice.get())
        
        ttk.Button(format_dialog, text="Export", command=do_export).pack(pady=10)
    
    def _do_export(self, format: str) -> None:
        """Perform the export."""
        output_file = filedialog.asksaveasfilename(
            title=f"Export as {format.upper()}",
            defaultextension=f".{format}",
            filetypes=[(f"{format.upper()} Files", f"*.{format}"), ("All Files", "*.*")]
        )
        
        if not output_file:
            return
        
        try:
            self.translator.export_translations(output_file, format)
            messagebox.showinfo("Success", f"Exported translations to {output_file}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export: {str(e)}")
    
    def _show_preferences(self) -> None:
        """Show preferences dialog."""
        # Simple preferences dialog
        pref_dialog = tk.Toplevel(self.root)
        pref_dialog.title("Preferences")
        pref_dialog.geometry("400x300")
        pref_dialog.transient(self.root)
        
        # Cache settings
        ttk.Label(pref_dialog, text="Translation Memory", font=("TkDefaultFont", 12, "bold")).pack(pady=10)
        
        use_cache = tk.BooleanVar(value=self.config.use_cache)
        ttk.Checkbutton(pref_dialog, text="Use Translation Memory Cache", 
                       variable=use_cache).pack(anchor="w", padx=20)
        
        preserve_tokens = tk.BooleanVar(value=self.config.preserve_tokens)
        ttk.Checkbutton(pref_dialog, text="Preserve Special Tokens", 
                       variable=preserve_tokens).pack(anchor="w", padx=20)
        
        def save_prefs():
            self.config.use_cache = use_cache.get()
            self.config.preserve_tokens = preserve_tokens.get()
            self.config_manager.save()
            pref_dialog.destroy()
        
        ttk.Button(pref_dialog, text="Save", command=save_prefs).pack(pady=20)
    
    def _show_about(self) -> None:
        """Show about dialog."""
        messagebox.showinfo(
            "About RPY Translator",
            "RPY Translator v1.0\n\n"
            "A tool for translating Ren'Py game files.\n\n"
            "Supports multiple translation engines:\n"
            "- Mock (for testing)\n"
            "- LibreTranslate\n"
            "- Argos Translate (offline)"
        )


def run_gui() -> None:
    """Run the GUI application."""
    root = tk.Tk()
    app = TranslatorGUI(root)
    root.mainloop()
