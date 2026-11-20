import tkinter as tk
from tkinter import ttk, messagebox, font
import yt_dlp
import threading


class YouTubeDownloaderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Video Downloader")
        self.root.geometry("600x450")
        self.root.resizable(False, False)
        
        # Configure styles
        self.setup_styles()
        
        self.create_widgets()
    
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure button style
        style.configure('Download.TButton', 
                        font=('Helvetica', 11, 'bold'),
                        padding=10)
        
        # Configure label style
        style.configure('Title.TLabel',
                        font=('Helvetica', 16, 'bold'),
                        foreground='#FF0000')
        
        style.configure('Header.TLabel',
                        font=('Helvetica', 10),
                        foreground='#666666')
    
    def create_widgets(self):
        # Main container frame
        main_frame = ttk.Frame(self.root, padding="30")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(
            main_frame, 
            text="📺 YouTube Video Downloader",
            style='Title.TLabel'
        )
        title_label.pack(pady=(0, 25))
        
        # URL Label and Entry
        url_frame = ttk.Frame(main_frame)
        url_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(url_frame, text="🔗 Video URL:", style='Header.TLabel').pack(anchor=tk.W)
        
        self.url_entry = ttk.Entry(url_frame, font=('Helvetica', 10))
        self.url_entry.pack(fill=tk.X, pady=(5, 0), ipady=8)
        self.url_entry.focus()
        
        # Format Selection
        format_frame = ttk.Frame(main_frame)
        format_frame.pack(fill=tk.X, pady=(0, 20))
        
        ttk.Label(format_frame, text="⚙️ Quality:", style='Header.TLabel').pack(anchor=tk.W)
        
        self.format_var = tk.StringVar(value="best")
        format_combo = ttk.Combobox(
            format_frame, 
            textvariable=self.format_var,
            values=["best", "bestvideo+bestaudio/best", "worst", "mp4", "mp3"],
            state="readonly",
            font=('Helvetica', 10),
            height=5
        )
        format_combo.pack(fill=tk.X, pady=(5, 0), ipady=5)
        
        # Download Button
        self.download_button = ttk.Button(
            main_frame, 
            text="⬇️  Download Video",
            style='Download.TButton',
            command=self.start_download
        )
        self.download_button.pack(fill=tk.X, pady=(0, 20))
        
        # Progress Bar
        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(progress_frame, text="📊 Progress:", style='Header.TLabel').pack(anchor=tk.W)
        
        self.progress = ttk.Progressbar(
            progress_frame, 
            mode='indeterminate',
            style='Horizontal.TProgressbar'
        )
        self.progress.pack(fill=tk.X, pady=(5, 0), ipady=5)
        
        # Status Label
        self.status_label = ttk.Label(
            main_frame, 
            text="✅ Ready to download",
            font=('Helvetica', 9),
            foreground='#666666'
        )
        self.status_label.pack(pady=5)
        
        # Bind Enter key to download
        self.url_entry.bind('<Return>', lambda e: self.start_download())
    
    def start_download(self):
        url = self.url_entry.get().strip()
        
        if not url:
            messagebox.showwarning("Warning", "Please enter a YouTube URL")
            return
        
        self.download_button.config(state="disabled")
        self.progress.start()
        self.status_label.config(text="Downloading...")
        
        # Run download in separate thread to prevent GUI freezing
        thread = threading.Thread(target=self.download_video, args=(url,))
        thread.daemon = True
        thread.start()
    
    def download_video(self, url):
        try:
            format_option = self.format_var.get()
            
            ydl_opts = {
                "format": format_option,
                "progress_hooks": [self.progress_hook]
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            
            self.root.after(0, self.download_complete, True, "Download completed successfully!")
        
        except Exception as e:
            # If format is not available, try with a more flexible format
            if "not available" in str(e).lower() or "requested format" in str(e).lower():
                try:
                    self.root.after(0, lambda: self.status_label.config(text="Format not available, trying fallback..."))
                    # Try downloading without specifying a format, letting yt-dlp pick the best
                    ydl_opts = {
                        "progress_hooks": [self.progress_hook]
                    }
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        ydl.download([url])
                    self.root.after(0, self.download_complete, True, "Download completed successfully!")
                except Exception as fallback_error:
                    self.root.after(0, self.download_complete, False, f"Error during fallback: {str(fallback_error)}")
            else:
                self.root.after(0, self.download_complete, False, f"Error: {str(e)}")
    
    def progress_hook(self, d):
        if d['status'] == 'downloading':
            percent = d.get('_percent_str', 'N/A')
            self.root.after(0, lambda: self.status_label.config(text=f"Downloading... {percent}"))
    
    def download_complete(self, success, message):
        self.progress.stop()
        self.download_button.config(state="normal")
        self.status_label.config(text=message)
        
        if success:
            messagebox.showinfo("Success", message)
            self.url_entry.delete(0, tk.END)
        else:
            messagebox.showerror("Error", message)


if __name__ == "__main__":
    root = tk.Tk()
    app = YouTubeDownloaderGUI(root)
    root.mainloop()
