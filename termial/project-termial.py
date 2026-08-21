import subprocess
import os
import tkinter as tk
from tkinter import simpledialog
from datetime import datetime
import json
import threading
import sys 
import re
import shlex
import shutil
import pty
import select
import code
import io
from contextlib import redirect_stdout, redirect_stderr
import time
import termios
import tty

"""
TERMINAL APPLICATION WITH INTERACTIVE DATABASE SUPPORT

INTERACTIVE MODE FEATURES:
- MySQL: mysql -u root -p → Type SQL queries → exit; to quit
  Examples: show databases; SELECT * FROM users; CREATE TABLE test;
  
- PostgreSQL: psql -U user → Type SQL queries → \\q to quit
  Examples: \\dt (list tables), SELECT * FROM table;
  
- MongoDB: mongo → Type JS queries → exit to quit
  Examples: db.collection.find(); db.stats();

SUDO SUPPORT:
- Automatically prompts for password inside the GUI for system-level commands
- Password cached for 5 minutes
- Commands that trigger sudo: chmod, chown, systemctl, service, apt, brew, etc.

SHELL MODES: 
- Type 'bash', 'zsh', 'python', 'python3', or 'ai' to switch modes
- Type 'exit' to exit Python mode or close the app
"""

CSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
OSC_RE = re.compile(r"\x1b\][^\x07]*(?:\x07|\x1b\\)")

ANSI_STANDARD_COLORS = {
    0: "#000000",
    1: "#cd3131",
    2: "#0e9348",
    3: "#e5e510",
    4: "#0451a5",
    5: "#bc05bc",
    6: "#0598bc",
    7: "#e5e5e5",
}
ANSI_BRIGHT_COLORS = {
    0: "#666666",
    1: "#f14c4c",
    2: "#23d18b",
    3: "#f5f543",
    4: "#3b8eea",
    5: "#d670d6",
    6: "#29b8db",
    7: "#ffffff",
}


class AnsiTextRenderer:
    """Render ANSI-colored terminal output safely in a tkinter Text widget."""

    def __init__(self, text_widget, font=("Menlo", 13)):
        self.text = text_widget
        self.font = font
        self._tags = {}
        self._tag_counter = 0

    def _sanitize(self, data):
        data = OSC_RE.sub("", data)
        data = data.replace("\x00", "")
        data = data.replace("\x07", "")
        data = data.replace("\r\n", "\n")
        data = data.replace("\r", "\n")
        return data

    def _apply_sgr(self, state, params_str):
        if not params_str:
            state["fg"] = None
            state["bg"] = None
            state["bold"] = False
            return

        codes = params_str.split(";")
        idx = 0
        while idx < len(codes):
            part = codes[idx]
            if part == "":
                part = "0"
            try:
                code = int(part)
            except ValueError:
                idx += 1
                continue

            if code == 0:
                state["fg"] = None
                state["bg"] = None
                state["bold"] = False
            elif code == 1:
                state["bold"] = True
            elif code == 22:
                state["bold"] = False
            elif 30 <= code <= 37:
                state["fg"] = ANSI_STANDARD_COLORS[code - 30]
            elif code == 39:
                state["fg"] = None
            elif 40 <= code <= 47:
                state["bg"] = ANSI_STANDARD_COLORS[code - 40]
            elif code == 49:
                state["bg"] = None
            elif 90 <= code <= 97:
                state["fg"] = ANSI_BRIGHT_COLORS[code - 90]
            elif 100 <= code <= 107:
                state["bg"] = ANSI_BRIGHT_COLORS[code - 100]
            elif code == 38 and idx + 4 < len(codes) and codes[idx + 1] == "2":
                r, g, b = (int(codes[idx + 2]), int(codes[idx + 3]), int(codes[idx + 4]))
                state["fg"] = f"#{r:02x}{g:02x}{b:02x}"
                idx += 4
            elif code == 48 and idx + 4 < len(codes) and codes[idx + 1] == "2":
                r, g, b = (int(codes[idx + 2]), int(codes[idx + 3]), int(codes[idx + 4]))
                state["bg"] = f"#{r:02x}{g:02x}{b:02x}"
                idx += 4
            idx += 1

    def _tag_for_state(self, state, default_fg=None):
        fg = state.get("fg") or default_fg
        bg = state.get("bg")
        bold = state.get("bold", False)
        key = (fg, bg, bold)
        if key not in self._tags:
            tag_name = f"ansi_{self._tag_counter}"
            self._tag_counter += 1
            opts = {}
            if fg:
                opts["foreground"] = fg
            if bg:
                opts["background"] = bg
            if bold:
                opts["font"] = (self.font[0], self.font[1], "bold")
            if opts:
                self.text.tag_configure(tag_name, **opts)
            self._tags[key] = tag_name if opts else None
        return self._tags[key]

    def insert(self, data, default_fg=None, extra_tags=()):
        if not data:
            return

        data = self._sanitize(data)
        state = {"fg": None, "bg": None, "bold": False}
        idx = 0
        length = len(data)

        while idx < length:
            char = data[idx]
            if char == "\x1b" and idx + 1 < length and data[idx + 1] == "[":
                match = CSI_RE.match(data, idx)
                if match:
                    sequence = match.group()
                    if sequence.endswith("m"):
                        self._apply_sgr(state, sequence[2:-1])
                    idx = match.end()
                    continue
                idx += 1
                continue

            if char == "\n":
                self.text.insert("end", "\n")
                idx += 1
                continue

            next_stop = idx
            while next_stop < length and data[next_stop] not in "\n\x1b":
                next_stop += 1

            chunk = data[idx:next_stop]
            if chunk:
                tag = self._tag_for_state(state, default_fg=default_fg)
                if tag or extra_tags:
                    self.text.insert("end", chunk, tuple(t for t in (tag,) + tuple(extra_tags) if t))
                else:
                    self.text.insert("end", chunk)
            idx = next_stop

# --- Configuration & AI Setup ---
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jarvis_config.json")
APP_FILE = os.path.abspath(__file__)
# THE PROVIDED KEY
DEFAULT_API_KEY = "AQ.Ab8RN6JUq8pilKm626vXuxUjoZOmOymvefBOdGyHZ_9RqDEYQg"

def get_api_key():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                data = json.load(f)
                key = data.get("gemini_api_key", "").strip()
                if key: return key
        except:
            pass
    return os.getenv("GEMINI_API_KEY", DEFAULT_API_KEY).strip()

try:
    import google.generativeai as genai
    API_KEY = get_api_key()
    if API_KEY:
        genai.configure(api_key=API_KEY)
        model = genai.GenerativeModel('gemini-1.5-flash')
        GEMINI_AVAILABLE = True
    else:
        GEMINI_AVAILABLE = False
except ImportError:
    GEMINI_AVAILABLE = False

class AIInterpreter:
    """Translates natural language to shell commands."""
    @staticmethod
    def interpret(query, shell_name="zsh"):
        if not GEMINI_AVAILABLE:
            query_lower = query.lower()
            if "open" in query_lower and "chrome" in query_lower:
                return "open -a 'Google Chrome'"
            if "list" in query_lower and "files" in query_lower:
                return "ls -la"
            return None

        try:
            prompt = f"Convert this natural language instruction into a single, valid macOS {shell_name} command. Output ONLY the command, no markdown, no quotes, no explanations. Instruction: {query}"
            response = model.generate_content(prompt)
            return response.text.strip().replace("`", "")
        except Exception as e:
            return None

class ShellHandler:
    """Manages shell execution and state."""
    def __init__(self):
        self.cwd = os.getcwd()
        self.mode = "zsh" # Default to shell for instant results
        self.shell_path = self._detect_shell("zsh")
        self.python_console = code.InteractiveConsole()
        self.python_more = False
        self.current_process = None
        self.sudo_password = None
        self.sudo_password_time = None
        self.sudo_password_timeout = 300

    def _detect_shell(self, name):
        if name == "zsh" and os.path.exists("/bin/zsh"):
            return "/bin/zsh"
        if name == "bash" and os.path.exists("/bin/bash"):
            return "/bin/bash"
        return "/bin/sh"

    def _get_sudo_password(self):
        """Get password from cache if valid, or prompt user for new password."""
        current_time = time.time()
        
        if self.sudo_password and self.sudo_password_time:
            if (current_time - self.sudo_password_time) < self.sudo_password_timeout:
                return self.sudo_password
        
        self.sudo_password = None
        self.sudo_password_time = None
        return None
    
    def _prompt_for_password(self):
        """Prompt user for sudo password - will be handled by terminal GUI."""
        return None  # Terminal will handle password prompting
    
    def _cache_sudo_password(self, password):
        """Cache the sudo password with timestamp."""
        self.sudo_password = password
        self.sudo_password_time = time.time()
    
    def _needs_sudo(self, cmd):
        """Determine if command needs sudo elevation (system-level, not database password)."""
        cmd_lower = cmd.strip().lower()
        
        # Commands that need system sudo elevation
        # Note: brew is removed here since Homebrew manages its own permissions
        system_sudo_keywords = [
            'chmod', 'chown', 'useradd', 'usermod', 'userdel',
            'systemctl', 'service', 'apt', 'yum', 'pacman', 'snap',
            'mount', 'umount', 'fdisk', 'ifconfig', 'iptables',
            'visudo', 'reboot', 'shutdown', 'halt'
        ]
        
        system_paths = ['/etc/', '/var/', '/root/', '/sys/', '/proc/', '/dev/', '/boot/']
        
        # Check for explicit sudo
        if cmd_lower.startswith('sudo'):
            return True
        
        # Check for system-level commands
        for keyword in system_sudo_keywords:
            if keyword in cmd_lower:
                return True
        
        # Check for system paths being accessed
        for path in system_paths:
            if path in cmd_lower:
                return True
        
        # Database commands (mysql, psql, mongo) don't need sudo - they use database auth
        # File management tools don't need sudo if they have password/auth flags
        if any(db in cmd_lower for db in ['mysql', 'psql', 'mongo', 'sqlite3']):
            return False
        
        # Homebrew commands don't need sudo - they manage their own permissions
        if cmd_lower.startswith('brew'):
            return False
        
        return False
    
    def _prepare_sudo_command(self, cmd):
        """Prepare command with sudo if needed."""
        if cmd.strip().lower().startswith('sudo'):
            return cmd
        
        password = self._get_sudo_password()
        if not password:
            password = self._prompt_for_password()
            if not password:
                return None
            self._cache_sudo_password(password)
        
        return f"echo '{password}' | sudo -S {cmd}"

    def set_mode(self, mode):
        if mode in ["ai", "bash", "zsh", "python", "python3"]:
            self.mode = "python" if mode == "python3" else mode
            if mode not in ["ai", "python", "python3"]:
                self.shell_path = self._detect_shell(mode)
            if self.mode == "python":
                self.python_more = False
            return True
        return False

    def execute_python(self, line):
        f = io.StringIO()
        err = io.StringIO()
        try:
            with redirect_stdout(f), redirect_stderr(err):
                self.python_more = self.python_console.push(line)
        except SystemExit:
            self.mode = "zsh"
            return "Exiting Python mode... Switched to ZSH.\n", ""
        except Exception as e:
            return "", str(e) + "\n"
        
        return f.getvalue(), err.getvalue()

    def interrupt(self):
        if self.current_process:
            try:
                self.current_process.terminate()
                return True
            except:
                pass
        return False

    def install_home(self):
        """Install a small launcher in the user's home folder."""
        try:
            home = os.path.expanduser("~")
            install_dir = os.path.join(home, "bin")
            if not os.path.isdir(install_dir):
                install_dir = os.path.join(home, ".local", "bin")

            os.makedirs(install_dir, exist_ok=True)

            launcher_path = os.path.join(install_dir, "termial")
            python_path = shlex.quote(sys.executable)
            app_path = shlex.quote(APP_FILE)
            launcher = (
                "#!/bin/sh\n"
                f"cd {shlex.quote(os.path.dirname(APP_FILE))} || exit 1\n"
                f"exec {python_path} {app_path} \"$@\"\n"
            )

            with open(launcher_path, "w", encoding="utf-8") as f:
                f.write(launcher)
            os.chmod(launcher_path, 0o755)

            path_note = ""
            current_path = os.environ.get("PATH", "")
            if install_dir not in current_path.split(os.pathsep):
                path_note = (
                    f"\nAdd this to your shell profile if 'termial' is not found:\n"
                    f"export PATH={shlex.quote(install_dir)}:$PATH\n"
                )

            return (
                f"Installed home launcher: {launcher_path}\n"
                f"Run it with: termial\n"
                f"{path_note}"
            ), ""
        except Exception as e:
            return "", f"Home install failed: {str(e)}\n"

    def _split_command(self, cmd):
        try:
            return shlex.split(cmd), None
        except ValueError as e:
            return None, f"Command parse error: {str(e)}\n"

    def _build_installer_command(self, cmd):
        parts, error = self._split_command(cmd)
        if error:
            return None, error
        if not parts:
            return None, None

        tool = parts[0].lower()
        if tool == "npm" and len(parts) >= 2 and parts[1].lower() in ["install", "i", "add"]:
            npm_path = shutil.which("npm")
            if not npm_path:
                return None, "npm was not found. Install Node.js/npm and make sure npm is on PATH.\n"
            action = "install" if parts[1].lower() in ["i", "add"] else parts[1]
            return [npm_path, action] + parts[2:], None

        if tool in ["pip", "pip3"] and len(parts) >= 2 and parts[1].lower() == "install":
            return [sys.executable, "-m", "pip", "install"] + parts[2:], None

        if tool in ["python", "python3"] and len(parts) >= 2 and parts[1].lower() == "install":
            return [sys.executable, "-m", "pip", "install"] + parts[2:], None

        # Homebrew support - all brew commands including services
        if tool == "brew":
            brew_path = shutil.which("brew")
            if not brew_path:
                return None, "Homebrew was not found. Install Homebrew from https://brew.sh/\n"
            # Handle all brew commands (install, uninstall, upgrade, update, services, etc.)
            return [brew_path] + parts[1:], None

        if tool == "install" and len(parts) >= 3:
            install_type = parts[1].lower()
            if install_type in ["pip", "pip3", "python", "python3"]:
                return [sys.executable, "-m", "pip", "install"] + parts[2:], None
            if install_type == "npm":
                npm_path = shutil.which("npm")
                if not npm_path:
                    return None, "npm was not found. Install Node.js/npm and make sure npm is on PATH.\n"
                return [npm_path, "install"] + parts[2:], None
            if install_type == "brew":
                brew_path = shutil.which("brew")
                if not brew_path:
                    return None, "Homebrew was not found. Install Homebrew from https://brew.sh/\n"
                return [brew_path, "install"] + parts[2:], None

        return None, None

    def is_installer_command(self, cmd):
        installer_argv, installer_error = self._build_installer_command(cmd)
        return installer_argv is not None and installer_error is None

    def _execute_process(self, argv, columns=120, lines=40):
        try:
            self.current_process = subprocess.Popen(
                argv,
                cwd=self.cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=self._build_env(columns, lines)
            )
            stdout, stderr = self.current_process.communicate()
            return_code = self.current_process.returncode
            self.current_process = None

            if return_code != 0:
                stderr += f"\nCommand exited with code {return_code}\n"
            return stdout, stderr
        except FileNotFoundError:
            self.current_process = None
            return "", f"Command not found: {argv[0]}\n"
        except Exception as e:
            self.current_process = None
            return "", f"Execution error: {str(e)}\n"

    def _build_env(self, columns=120, lines=40):
        env = os.environ.copy()
        env.setdefault("TERM", "xterm-256color")
        env.setdefault("COLORTERM", "truecolor")
        env["COLUMNS"] = str(columns)
        env["LINES"] = str(lines)
        return env

    def _execute_shell_pty(self, cmd, shell_path, columns=120, lines=40):
        master_fd = None
        slave_fd = None
        try:
            master_fd, slave_fd = pty.openpty()
            env = self._build_env(columns, lines)

            self.current_process = subprocess.Popen(
                [shell_path, "-c", cmd],
                cwd=self.cwd,
                stdin=slave_fd,
                stdout=slave_fd,
                stderr=slave_fd,
                env=env,
                close_fds=True,
            )
            os.close(slave_fd)
            slave_fd = None

            output_chunks = []
            while True:
                if self.current_process.poll() is not None:
                    while True:
                        try:
                            chunk = os.read(master_fd, 4096)
                        except OSError:
                            break
                        if not chunk:
                            break
                        output_chunks.append(chunk)
                    break

                ready, _, _ = select.select([master_fd], [], [], 0.05)
                if not ready:
                    continue
                try:
                    chunk = os.read(master_fd, 4096)
                except OSError:
                    break
                if not chunk:
                    break
                output_chunks.append(chunk)

            return_code = self.current_process.wait()
            self.current_process = None
            stdout = b"".join(output_chunks).decode("utf-8", errors="replace")

            stderr = ""
            if return_code != 0:
                stderr = f"\nCommand exited with code {return_code}\n"
            return stdout, stderr
        except FileNotFoundError:
            self.current_process = None
            return "", f"Command not found: {shell_path}\n"
        except Exception as e:
            self.current_process = None
            return "", f"Execution error: {str(e)}\n"
        finally:
            if slave_fd is not None:
                try:
                    os.close(slave_fd)
                except OSError:
                    pass
            if master_fd is not None:
                try:
                    os.close(master_fd)
                except OSError:
                    pass

    def execute(self, cmd, columns=120, lines=40):
        if self.mode == "python":
            return self.execute_python(cmd)

        cmd_lower = cmd.strip().lower()
        if cmd_lower in ["home install", "install home", "home-install", "install-home"]:
            return self.install_home()

        installer_argv, installer_error = self._build_installer_command(cmd)
        if installer_error:
            return "", installer_error
        if installer_argv:
            return self._execute_process(installer_argv)

        # Internal CD handling
        if cmd.startswith("cd ") or cmd == "cd":
            try:
                path = cmd[3:].strip() or os.path.expanduser("~")
                if path == "~": path = os.path.expanduser("~")
                target = os.path.expandvars(os.path.expanduser(path))
                if os.path.isdir(target):
                    os.chdir(target)
                    self.cwd = os.getcwd()
                    return "", ""
                else:
                    return "", f"cd: no such file or directory: {path}\n"
            except Exception as e:
                return "", f"cd error: {str(e)}\n"

        try:
            # Check if command needs sudo elevation for files, MySQL, or system access
            if self._needs_sudo(cmd) and not cmd.strip().lower().startswith('sudo'):
                prepared_cmd = self._prepare_sudo_command(cmd)
                if prepared_cmd is None:
                    return "", "Password entry cancelled.\n"
                cmd = prepared_cmd
            
            # Execute in the selected shell through a PTY so TUI tools like fastfetch
            # get proper terminal size, colors, and layout.
            exec_shell = self.shell_path if self.mode != "ai" else self._detect_shell("zsh")
            return self._execute_shell_pty(cmd, exec_shell, columns=columns, lines=lines)
        except Exception as e:
            self.current_process = None
            return "", f"Execution error: {str(e)}\n"

class NanoEditor:
    """Nano-like text editor integrated with the terminal."""
    
    def __init__(self, parent, filepath, callback):
        self.parent = parent
        self.filepath = os.path.abspath(filepath)
        self.callback = callback
        self.modified = False
        self.original_content = ""
        
        # Create editor window
        self.window = tk.Toplevel(parent)
        self.window.title(f"Nano Editor - {os.path.basename(self.filepath)}")
        self.window.geometry("1000x700")
        self.window.configure(bg="#1a1a1a")
        
        # Handle window close
        self.window.protocol("WM_DELETE_WINDOW", self.on_close)
        
        self._setup_ui()
        self._load_file()
        
    def _setup_ui(self):
        # Top menu bar
        self.menubar = tk.Frame(self.window, bg="#2a2a2a", height=30)
        self.menubar.pack(fill="x", side="top")
        
        # Help text
        help_text = "^S Save | ^X Exit | ^C Copy | ^V Paste | ^F Find"
        self.help_label = tk.Label(
            self.menubar, text=help_text, fg="#888", bg="#2a2a2a",
            font=("Menlo", 10)
        )
        self.help_label.pack(side="left", padx=10, pady=5)
        
        # File status
        self.status_label = tk.Label(
            self.menubar, text="", fg="#00ff00", bg="#2a2a2a",
            font=("Menlo", 10)
        )
        self.status_label.pack(side="right", padx=10, pady=5)
        
        # Line number column
        self.line_numbers = tk.Text(
            self.window, bg="#1a1a1a", fg="#666", font=("Menlo", 13),
            width=5, padx=5, pady=10, state="disabled", bd=0
        )
        self.line_numbers.pack(side="left", fill="y")
        
        # Main text editor
        self.text = tk.Text(
            self.window, bg="#0a0a0a", fg="#d4d4d4", insertbackground="#ffffff",
            font=("Menlo", 13), bd=0, padx=10, pady=10, undo=True,
            wrap="none"
        )
        self.text.pack(fill="both", expand=True, side="left")
        
        # Scrollbar
        self.scrollbar = tk.Scrollbar(self.window, command=self._on_scroll)
        self.scrollbar.pack(side="right", fill="y")
        self.text.config(yscrollcommand=self.scrollbar.set)
        
        # Configure tags
        self.text.tag_configure("found", background="#333333")
        
        # Bindings
        self.text.bind("<Key>", self._on_key)
        self.text.bind("<Control-s>", self.save_file)
        self.text.bind("<Control-x>", self.on_close)
        self.text.bind("<Control-c>", self.copy_text)
        self.text.bind("<Control-v>", self.paste_text)
        self.text.bind("<Control-f>", self.find_text)
        self.text.bind("<Control-g>", self.find_next)
        self.text.bind("<Control-n>", self.new_line)
        self.text.bind("<Control-o>", self.open_file)
        self.text.bind("<Control-w>", self.save_as)
        self.text.bind("<KeyRelease>", self._on_text_change)
        self.text.bind("<MouseWheel>", self._on_mousewheel)
        
        # Sync scroll
        self.text.bind("<Button-1>", self._update_line_numbers)
        
    def _on_mousewheel(self, event):
        self.text.yview_scroll(int(-1*(event.delta/120)), "units")
        
    def _on_scroll(self, *args):
        self.text.yview(*args)
        self.line_numbers.yview(*args)
        
    def _update_line_numbers(self, event=None):
        line_count = int(self.text.index("end-1c").split(".")[0])
        line_numbers = "\n".join(str(i) for i in range(1, line_count + 1))
        self.line_numbers.config(state="normal")
        self.line_numbers.delete("1.0", "end")
        self.line_numbers.insert("1.0", line_numbers)
        self.line_numbers.config(state="disabled")
        
    def _on_text_change(self, event=None):
        if not self.modified:
            self.modified = True
            self.window.title(f"Nano Editor - {os.path.basename(self.filepath)} *")
            self.status_label.config(text="Modified")
        self._update_line_numbers()
        
    def _on_key(self, event):
        # Prevent default behavior for our shortcuts
        if event.state & 0x0004:  # Control key
            if event.keysym.lower() in ['s', 'x', 'c', 'v', 'f', 'g', 'n', 'o', 'w']:
                return "break"
        return None
        
    def _load_file(self):
        try:
            if os.path.exists(self.filepath):
                with open(self.filepath, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
                self.text.insert("1.0", content)
                self.original_content = content
                self.status_label.config(text=f"Loaded: {self.filepath}")
            else:
                self.status_label.config(text=f"New file: {self.filepath}")
            self._update_line_numbers()
        except Exception as e:
            self.status_label.config(text=f"Error loading: {str(e)}", fg="#ff3333")
            
    def save_file(self, event=None):
        try:
            content = self.text.get("1.0", "end-1c")
            with open(self.filepath, "w", encoding="utf-8") as f:
                f.write(content)
            self.modified = False
            self.original_content = content
            self.window.title(f"Nano Editor - {os.path.basename(self.filepath)}")
            self.status_label.config(text="Saved!", fg="#00ff00")
            return "break"
        except Exception as e:
            self.status_label.config(text=f"Error saving: {str(e)}", fg="#ff3333")
            return "break"
            
    def save_as(self, event=None):
        from tkinter import filedialog
        filepath = filedialog.asksaveasfilename(
            initialdir=os.path.dirname(self.filepath),
            title="Save As",
            filetypes=[("All Files", "*.*")]
        )
        if filepath:
            old_filepath = self.filepath
            self.filepath = filepath
            if self.save_file():
                self.window.title(f"Nano Editor - {os.path.basename(self.filepath)}")
        return "break"
        
    def open_file(self, event=None):
        from tkinter import filedialog
        if self.modified:
            if not self._confirm_save():
                return
        filepath = filedialog.askopenfilename(
            initialdir=os.path.dirname(self.filepath),
            title="Open File",
            filetypes=[("All Files", "*.*")]
        )
        if filepath:
            self.filepath = filepath
            self.text.delete("1.0", "end")
            self._load_file()
        return "break"
        
    def copy_text(self, event=None):
        try:
            selection = self.text.get("sel.first", "sel.last")
            self.window.clipboard_clear()
            self.window.clipboard_append(selection)
            self.status_label.config(text="Copied!")
        except Exception:
            pass
        return "break"
        
    def paste_text(self, event=None):
        try:
            text = self.window.clipboard_get()
            self.text.insert("insert", text)
        except Exception:
            pass
        return "break"
        
    def find_text(self, event=None):
        from tkinter import simpledialog
        search_term = simpledialog.askstring("Find", "Search for:", parent=self.window)
        if search_term:
            self.search_term = search_term
            self.search_index = "1.0"
            self.find_next()
        return "break"
        
    def find_next(self, event=None):
        if not hasattr(self, 'search_term') or not self.search_term:
            return "break"
        
        pos = self.text.search(self.search_term, self.search_index, stopindex="end", nocase=True)
        if pos:
            self.text.tag_remove("found", "1.0", "end")
            end_pos = f"{pos}+{len(self.search_term)}c"
            self.text.tag_add("found", pos, end_pos)
            self.text.see(pos)
            self.search_index = end_pos
            self.status_label.config(text=f"Found: {self.search_term}")
        else:
            self.status_label.config(text="Not found", fg="#ff3333")
            self.search_index = "1.0"
        return "break"
        
    def new_line(self, event=None):
        self.text.insert("insert", "\n")
        return "break"
        
    def _confirm_save(self):
        from tkinter import messagebox
        if self.modified:
            response = messagebox.askyesnocancel(
                "Save Changes",
                f"Save changes to {os.path.basename(self.filepath)}?",
                parent=self.window
            )
            if response is True:
                self.save_file()
                return True
            elif response is False:
                return True
            else:
                return False
        return True
        
    def on_close(self, event=None):
        if self._confirm_save():
            self.window.destroy()
            if self.callback:
                self.callback()
        return "break"

class TerminalApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("My Own Terminal")
        self.root.geometry("1000x650")
        self.root.configure(bg="#0a0a0a")

        self.shell_handler = ShellHandler()
        self.history = []
        self.history_index = -1
        self.interactive_process = None
        self.interactive_master_fd = None
        self.interactive_command = None
        self.autocomplete_suggestions = []
        self.autocomplete_index = 0
        self._command_cache = None
        self._command_cache_time = 0
        self.password_mode = False
        self.pending_command = None
        self.nano_editor = None

        self._setup_ui()
        self.ansi_renderer = AnsiTextRenderer(self.output, font=("Menlo", 13))
        self.prompt()

    def _setup_ui(self):
        # Top Bar
        self.topbar = tk.Frame(self.root, bg="#1a1a1a", height=30)
        self.topbar.pack(fill="x")

        self.info_label = tk.Label(
            self.topbar, fg="#888", bg="#1a1a1a", font=("Menlo", 10),
            text=self._get_status_text()
        )
        self.info_label.pack(side="left", padx=10)
        self.clock = tk.Label(self.topbar, fg="#00ff00", bg="#1a1a1a", font=("Menlo", 10))
        self.clock.pack(side="right", padx=10)
        self._update_clock()

        # Output Area
        self.output = tk.Text(
            self.root, bg="#000000", fg="#d4d4d4", insertbackground="#ffffff",
            font=("Menlo", 13), bd=0, padx=10, pady=10, undo=True
        )
        self.output.pack(fill="both", expand=True)

        # Tags
        self.output.tag_configure("prompt", foreground="#00ccff", font=("Menlo", 13, "bold"))
        self.output.tag_configure("ai_log", foreground="#ffcc00")
        self.output.tag_configure("mode_change", foreground="#00ffaa", font=("Menlo", 13, "italic"))
        self.output.tag_configure("error", foreground="#ff3333")

        # Bindings
        self.output.bind("<Return>", self._on_enter)
        self.output.bind("<Up>", self._history_up)
        self.output.bind("<Down>", self._history_down)
        self.output.bind("<Control-l>", lambda e: self._clear_screen())
        self.output.bind("<Control-c>", self._on_interrupt)
        self.output.bind("<Tab>", self._on_tab)
        self.output.bind("<Key>", self._on_key_press)
        self.output.bind("<BackSpace>", self._on_backspace)

    def _terminal_size(self):
        try:
            width = self.output.winfo_width()
            height = self.output.winfo_height()
            if width <= 1:
                width = 980
            if height <= 1:
                height = 600

            font_name = self.output.cget("font")
            char_width = max(1, self.output.tk.call("font", "measure", font_name, "M"))
            line_height = max(1, self.output.tk.call("font", "metrics", font_name, "-linespace"))
            columns = max(80, int(width / char_width) - 2)
            lines = max(24, int(height / line_height) - 2)
            return columns, lines
        except Exception:
            return 120, 40

    def _on_interrupt(self, event=None):
        """Handles Ctrl+C to stop current execution or clear current line."""
        if self.interactive_process and self.interactive_process.poll() is None:
            try:
                os.write(self.interactive_master_fd, b"\x03")
            except Exception:
                pass
            self.output.insert("end", "^C\n", "error")
            return "break"

        interrupted = self.shell_handler.interrupt()
        
        # UI feedback
        self.output.insert("end", "^C\n", "error")
        if not interrupted:
            # If nothing was running, just give a new prompt (standard terminal behavior)
            self.prompt()
        
        return "break"

    def _get_status_text(self):
        mode_display = self.shell_handler.mode.upper()
        ai_status = 'Online' if GEMINI_AVAILABLE else 'Offline'
        return f"MODE: {mode_display} | AI: {ai_status} | Type 'bash', 'zsh', 'ai', or 'python3' to switch"

    def _update_clock(self):
        self.clock.config(text=datetime.now().strftime("%-H:%M %-d/%-m/%Y"))
        self.root.after(1000, self._update_clock)

    def get_prompt_text(self):
        if self.shell_handler.mode == "python":
            return "... " if self.shell_handler.python_more else ">>> "
        
        home = os.path.expanduser("~")
        cwd = self.shell_handler.cwd
        display_cwd = cwd.replace(home, "~") if cwd.startswith(home) else cwd
        user = os.getenv("USER", "user")
        mode_char = "🤖" if self.shell_handler.mode == "ai" else "🐚"
        return f"{mode_char} {user}@{self.shell_handler.mode} {display_cwd} ❯ "

    def prompt(self):
        self.output.insert("end", self.get_prompt_text(), "prompt")
        self.output.mark_set("insert", "end")
        self.output.see("end")

    def _on_enter(self, event=None):
        line = self.output.get("insert linestart", "insert lineend")
        p_text = self.get_prompt_text()

        if p_text in line:
            cmd = line.split(p_text)[-1].strip()
        else:
            # Fallback if prompt was deleted
            cmd = line.strip()

        # Handle password mode
        if self.password_mode:
            self.output.insert("end", "\n")
            self.shell_handler._cache_sudo_password(cmd)
            password = cmd
            self.password_mode = False
            
            if self.pending_command:
                cmd_to_exec = self.pending_command
                self.pending_command = None
                prepared_cmd = self.shell_handler._prepare_sudo_command(cmd_to_exec)
                if prepared_cmd:
                    threading.Thread(target=self._process_command, args=(prepared_cmd,), daemon=True).start()
            return "break"

        # If there's an active autocomplete suggestion, accept it now and update cmd
        try:
            if self.autocomplete_suggestions:
                current_input = self._get_current_input()
                words = current_input.split()
                if words:
                    last_word = words[-1]
                    selected = self.autocomplete_suggestions[self.autocomplete_index]
                    new_input = current_input[:-len(last_word)] + selected
                    if len(words) == 1 and not selected.endswith("/"):
                        new_input += " "
                    # Replace the current line with the accepted completion
                    self._replace_current_line(new_input)
                    cmd = new_input.strip()
                # Clear ghost suggestion and state
                self._clear_autocomplete_suggestion()
                self.autocomplete_suggestions = []
                self.autocomplete_index = 0
        except Exception:
            # If anything goes wrong accepting suggestion, fall back to original cmd
            pass

        self.output.insert("end", "\n")

        if cmd:
            # If there's an active interactive process (MySQL, psql, mongo, bash, etc.)
            if self.interactive_process and self.interactive_process.poll() is None:
                # Check if this is a password input - don't show it
                last_line = self.output.get("end-2c linestart", "end-1c")
                if "password" in last_line.lower():
                    # Replace the visible text with asterisks
                    self.output.delete("insert linestart", "end")
                    self.output.insert("insert linestart", last_line + "****\n")
                
                self._send_to_interactive_process(cmd)
                return "break"

            if cmd in ["ai", "bash", "zsh", "python", "python3"]:
                self.shell_handler.set_mode(cmd)
                self.output.insert("end", f"🔄 Switched to {cmd.upper()} mode\n", "mode_change")
                if self.shell_handler.mode == "python":
                    banner = f"Python {sys.version} on {sys.platform}\nType \"help\", \"copyright\", \"credits\" or \"license\" for more information.\n"
                    self.output.insert("end", banner)
                self.info_label.config(text=self._get_status_text())
                self.prompt()
                return "break"

            self.history.append(cmd)
            self.history_index = len(self.history)

            if cmd == "exit":
                if self.shell_handler.mode == "python":
                    self.shell_handler.set_mode("zsh")
                    self.output.insert("end", "🔄 Exiting Python mode... Switched to ZSH\n", "mode_change")
                    self.info_label.config(text=self._get_status_text())
                    self.prompt()
                    return "break"
                self.root.destroy()
                return "break"
            elif cmd == "clear":
                self._clear_screen()
                return "break"

            if self._is_aicli_command(cmd):
                self._start_embedded_aicli(cmd)
                return "break"

            threading.Thread(target=self._process_command, args=(cmd,), daemon=True).start()
        else:
            if self.interactive_process and self.interactive_process.poll() is None:
                self._send_to_interactive_process("")
                return "break"
            self.prompt()

        return "break"
    def _on_backspace(self, event):
        line_start = self.output.index("insert linestart")
        prompt_text = self.get_prompt_text()
        prompt_end = f"{line_start}+{len(prompt_text)}c"
        if self.output.compare("insert", "<=", prompt_end):
            return "break"
        return None

    def _is_aicli_command(self, cmd):
        try:
            parts = shlex.split(cmd.strip()) if cmd.strip() else []
        except ValueError:
            parts = cmd.strip().split()
        if not parts:
            return False
        first = parts[0].lower()
        return first in ["agent", "codex", "aicli", "ai-cli"] or cmd.strip().lower().startswith("ai cli")

    def _resolve_aicli_command(self, cmd):
        try:
            parts = shlex.split(cmd.strip())
        except ValueError:
            parts = cmd.strip().split()

        if not parts:
            return None, None

        requested = parts[0].lower()
        args = parts[1:]
        if requested == "ai-cli":
            requested = "aicli"
        elif requested == "ai" and len(parts) > 1 and parts[1].lower() == "cli":
            requested = "aicli"
            args = parts[2:]

        candidates = [requested, "codex", "agent", "aicli"]
        for candidate in candidates:
            if candidate and shutil.which(candidate):
                return candidate, [candidate] + args
        return None, None

    def _start_embedded_aicli(self, cmd):
        command, argv = self._resolve_aicli_command(cmd)
        if not command:
            self.output.insert(
                "end",
                "AICLI was not found. Install 'codex', 'agent', or 'aicli' and make sure it is on PATH.\n",
                "error"
            )
            self.prompt()
            return

        try:
            master_fd, slave_fd = pty.openpty()
            env = os.environ.copy()
            env.setdefault("TERM", "xterm-256color")

            self.interactive_process = subprocess.Popen(
                argv,
                cwd=self.shell_handler.cwd,
                stdin=slave_fd,
                stdout=slave_fd,
                stderr=slave_fd,
                text=False,
                env=env,
                close_fds=True
            )
            os.close(slave_fd)
            self.interactive_master_fd = master_fd
            self.interactive_command = command
            self.info_label.config(text=f"MODE: AICLI | RUNNING: {command} | Ctrl+C to interrupt")
            self.output.insert("end", f"Starting {command} inside this terminal...\n", "mode_change")

            threading.Thread(target=self._read_interactive_output, daemon=True).start()
            threading.Thread(target=self._watch_interactive_process, daemon=True).start()
        except Exception as e:
            self.interactive_process = None
            self.interactive_master_fd = None
            self.interactive_command = None
            self.output.insert("end", f"Could not start AICLI inside this terminal: {str(e)}\n", "error")
            self.info_label.config(text=self._get_status_text())
            self.prompt()

    def _start_interactive_command(self, cmd):
        """Start an interactive shell command inside a PTY so the user can respond to prompts."""
        try:
            master_fd, slave_fd = pty.openpty()
            env = os.environ.copy()
            env.setdefault("TERM", "xterm-256color")

            shell_path = self.shell_handler.shell_path or self.shell_handler._detect_shell("zsh")
            argv = [shell_path, "-c", cmd]

            self.interactive_process = subprocess.Popen(
                argv,
                cwd=self.shell_handler.cwd,
                stdin=slave_fd,
                stdout=slave_fd,
                stderr=slave_fd,
                text=False,
                env=env,
                close_fds=True,
                start_new_session=True
            )
            os.close(slave_fd)
            slave_fd = None
            self.interactive_master_fd = master_fd
            self.interactive_command = cmd
            
            # Better status message for MySQL, brew services, and other interactive tools
            cmd_name = cmd.split()[0].lower()
            if 'mysql' in cmd_name:
                status_msg = "MODE: INTERACTIVE | MySQL - Type SQL queries | Type 'exit;' to quit"
            elif 'psql' in cmd_name:
                status_msg = "MODE: INTERACTIVE | PostgreSQL - Type SQL queries | Type '\\q' to quit"
            elif 'mongo' in cmd_name:
                status_msg = "MODE: INTERACTIVE | MongoDB - Type queries | Type 'exit' to quit"
            elif 'brew' in cmd_name:
                # Special handling for brew services
                if 'services' in cmd.lower():
                    if 'start' in cmd.lower():
                        status_msg = "MODE: INTERACTIVE | Brew Services - Starting service..."
                    elif 'stop' in cmd.lower():
                        status_msg = "MODE: INTERACTIVE | Brew Services - Stopping service..."
                    elif 'restart' in cmd.lower():
                        status_msg = "MODE: INTERACTIVE | Brew Services - Restarting service..."
                    else:
                        status_msg = "MODE: INTERACTIVE | Brew Services - Managing services"
                else:
                    status_msg = "MODE: INTERACTIVE | Homebrew - Running brew command"
            else:
                status_msg = f"MODE: INTERACTIVE | {cmd_name.upper()} | Ctrl+C or 'exit' to quit"
            
            self.info_label.config(text=status_msg)
            self.output.insert("end", f"Starting interactive: {cmd}\n", "mode_change")

            threading.Thread(target=self._read_interactive_output, daemon=True).start()
            threading.Thread(target=self._watch_interactive_process, daemon=True).start()
        except Exception as e:
            self.interactive_process = None
            self.interactive_master_fd = None
            self.interactive_command = None
            self.output.insert("end", f"Could not start interactive command: {str(e)}\n", "error")
            self.info_label.config(text=self._get_status_text())
            self.prompt()

    def _send_to_interactive_process(self, text):
        try:
            # Send input without displaying it if it's a password
            os.write(self.interactive_master_fd, (text + "\n").encode())
        except Exception as e:
            self.output.insert("end", f"Could not send input: {str(e)}\n", "error")

    def _read_interactive_output(self):
        while self.interactive_process and self.interactive_process.poll() is None:
            try:
                data = os.read(self.interactive_master_fd, 4096)
                if not data:
                    break
                text = data.decode(errors="replace")
                
                # Don't display password prompts - just handle them silently
                if "password" not in text.lower():
                    self.root.after(0, lambda text=text: self._append_interactive_output(text))
                else:
                    # For password prompts, display them but don't show what's typed
                    self.root.after(0, lambda text=text: self._append_interactive_output(text))
            except OSError:
                break

    def _append_interactive_output(self, text):
        self.ansi_renderer.insert(text)
        self.output.mark_set("insert", "end")
        self.output.see("end")

    def _watch_interactive_process(self):
        process = self.interactive_process
        command = self.interactive_command
        return_code = process.wait()
        self.root.after(0, lambda: self._finish_interactive_process(command, return_code))

    def _finish_interactive_process(self, command, return_code):
        if self.interactive_master_fd is not None:
            try:
                os.close(self.interactive_master_fd)
            except OSError:
                pass

        self.interactive_process = None
        self.interactive_master_fd = None
        self.interactive_command = None
        self.info_label.config(text=self._get_status_text())
        
        # Only show exit message if command actually exited
        if return_code != 0 and "mysql" in command.lower():
            # For MySQL errors, just show the error came from MySQL (already displayed)
            self.output.insert("end", f"\n")
        elif return_code == 0:
            self.output.insert("end", f"\n✓ {command} exited successfully\n", "mode_change")
        else:
            self.output.insert("end", f"\n⚠️ {command} exited with code {return_code}\n", "error")
        self.prompt()

    def _process_command(self, cmd):
        actual_cmd = cmd
        mode = self.shell_handler.mode

        # Check if this is a nano command - use built-in editor
        if actual_cmd.strip().lower().startswith("nano "):
            self._launch_nano_editor(actual_cmd)
            return

        if mode == "ai":
            # Removed the "Thinking..." log for a cleaner experience
            interpreted = AIInterpreter.interpret(cmd, "zsh")
            if interpreted:
                self.root.after(0, lambda: self.output.insert("end", f"➔ {interpreted}\n", "ai_log"))
                actual_cmd = interpreted
            else:
                self.root.after(0, lambda: self.output.insert("end", "⚠️ AI fallback: Executing as raw command.\n", "error"))

        # Check if command needs sudo with password prompt inside GUI
        if self.shell_handler._needs_sudo(actual_cmd) and not actual_cmd.strip().lower().startswith('sudo'):
            cached_password = self.shell_handler._get_sudo_password()
            if not cached_password:
                self.root.after(0, lambda cmd=actual_cmd: self._prompt_for_password_gui(cmd))
                return
        def needs_database_password_prompt(cmd):
            """Check if command is mysql/psql with -p flag but no password."""
            lower = cmd.lower()
            if any(db in lower for db in ['mysql ', 'psql ', 'mongo ']):
                # Check if -p or --password is present
                if '-p ' in cmd or cmd.endswith('-p') or '--password' in lower:
                    # Check if password is NOT inline (no char after -p except space or nothing)
                    if '-p ' in cmd and not any(c not in ' \t' for c in cmd.split('-p ', 1)[1].split()[0]):
                        return True
                    if cmd.endswith('-p'):
                        return True
                    if '--password' in lower and '=' not in cmd.split('--password')[1].split()[0]:
                        return True
            return False

        # If command may require interactive terminal (sudo, pipe to bash, curl | bash, nano, or certain brew commands), run inside PTY so prompts work
        try:
            lower = actual_cmd.lower()
            # Only run brew commands interactively if they might need user input
            brew_needs_interactive = (
                lower.startswith("brew ") and 
                any(cmd in lower for cmd in ["install", "uninstall", "upgrade", "services", "update", "upgrade"])
            )
            needs_interactive = (
                "sudo " in lower or
                "| bash" in lower or
                ("curl" in lower and "|" in lower) or
                "|" in actual_cmd and actual_cmd.strip().startswith("curl") or
                needs_database_password_prompt(actual_cmd) or
                lower.startswith("nano ") or
                brew_needs_interactive
            )
        except Exception:
            needs_interactive = False

        if needs_interactive:
            # Start the command interactively so password prompts and piped installers work
            self.root.after(0, lambda actual_cmd=actual_cmd: self._start_interactive_command(actual_cmd))
            return

        if self._is_aicli_command(actual_cmd):
            self.root.after(0, lambda actual_cmd=actual_cmd: self._start_embedded_aicli(actual_cmd))
            return

        if self.shell_handler.is_installer_command(actual_cmd):
            self.root.after(0, lambda: self.info_label.config(text="MODE: INSTALLER | Installing packages..."))

        columns, lines = self._terminal_size()
        stdout, stderr = self.shell_handler.execute(actual_cmd, columns=columns, lines=lines)
        self.root.after(0, lambda: self._update_ui_after_exec(stdout, stderr))

    def _prompt_for_password_gui(self, cmd):
        """Prompt for password inside the terminal GUI."""
        self.output.insert("end", "[sudo] password for computer: ", "prompt")
        self.password_mode = True
        self.pending_command = cmd
        self.output.see("end")
        self.output.focus()

    def _update_ui_after_exec(self, stdout, stderr):
        try:
            if stdout:
                self.ansi_renderer.insert(stdout)
            if stderr:
                self.ansi_renderer.insert(stderr, default_fg="#ff3333", extra_tags=("error",))
        except Exception as e:
            self.output.insert("end", f"Display error: {str(e)}\n", "error")
        self.info_label.config(text=self._get_status_text())
        self.prompt()

    def _clear_screen(self):
        self.output.delete("1.0", "end")
        self.prompt()

    def _history_up(self, event):
        if self.history:
            self.history_index = max(0, self.history_index - 1)
            self._replace_current_line(self.history[self.history_index])
        return "break"

    def _history_down(self, event):
        if self.history:
            self.history_index = min(len(self.history), self.history_index + 1)
            if self.history_index == len(self.history):
                self._replace_current_line("")
            else:
                self._replace_current_line(self.history[self.history_index])
        return "break"

    def _replace_current_line(self, new_text):
        self.output.delete("insert linestart", "insert lineend")
        self.output.insert("insert", self.get_prompt_text(), "prompt")
        self.output.insert("insert", new_text)

    def _get_available_commands(self):
        """Get list of available commands from PATH, with caching."""
        import time
        current_time = time.time()
        if self._command_cache and (current_time - self._command_cache_time) < 60:
            return self._command_cache
        
        commands = set()
        paths = os.environ.get("PATH", "").split(os.pathsep)
        for path in paths:
            if os.path.isdir(path):
                try:
                    for item in os.listdir(path):
                        if os.access(os.path.join(path, item), os.X_OK):
                            commands.add(item)
                except (PermissionError, OSError):
                    pass
        
        self._command_cache = sorted(commands)
        self._command_cache_time = current_time
        return self._command_cache

    def _get_file_completions(self, prefix):
        """Get file/directory completions for the given prefix."""
        if not prefix:
            return []
        
        dirname = os.path.dirname(prefix)
        basename = os.path.basename(prefix)
        
        if not dirname:
            dirname = "."
        
        try:
            if os.path.isdir(dirname):
                completions = []
                for item in os.listdir(dirname):
                    if item.startswith(basename):
                        full_path = os.path.join(dirname, item)
                        if os.path.isdir(full_path):
                            completions.append(item + "/")
                        else:
                            completions.append(item)
                return sorted(completions)
        except (PermissionError, OSError):
            pass
        
        return []

    def _get_current_input(self):
        """Get the current input line (excluding prompt)."""
        line = self.output.get("insert linestart", "insert lineend")
        p_text = self.get_prompt_text()
        if p_text in line:
            return line.split(p_text)[-1]
        return line.strip()

    def _show_autocomplete_suggestion(self, suggestion):
        """Autocomplete suggestion disabled: no-op replacement."""
        return

    def _clear_autocomplete_suggestion(self):
        """Autocomplete clearing disabled: no-op replacement."""
        return

    def _on_key_press(self, event):
        """Key press handler: mask password input when in password mode."""
        if self.password_mode:
            # Schedule masking after the character is inserted
            self.root.after(1, self._mask_password_input)
        return None
    
    def _mask_password_input(self):
        """Replace visible password characters with asterisks."""
        if not self.password_mode:
            return
        
        try:
            line = self.output.get("insert linestart", "insert lineend")
            prompt_text = "[sudo] password for computer: "
            
            if prompt_text in line:
                password_part = line.split(prompt_text)[-1]
                # Count asterisks needed
                visible_part = "*" * len(password_part)
                
                # Replace the line with masked password
                self.output.delete("insert linestart", "insert lineend")
                self.output.insert("insert linestart", prompt_text)
                self.output.insert("insert", visible_part, "prompt")
                self.output.mark_set("insert", "insert lineend")
        except Exception:
            pass

    def _update_autocomplete_suggestion(self):
        """Autocomplete update disabled: no-op."""
        return

    def _on_tab(self, event):
        """Tab key handler: autocomplete disabled. Prevent default focus traversal."""
        return "break"

    def _launch_nano_editor(self, cmd):
        """Launch the built-in nano editor."""
        try:
            # Parse the nano command to get the filename
            parts = cmd.strip().split()
            if len(parts) < 2:
                self.output.insert("end", "Usage: nano <filename>\n", "error")
                self.prompt()
                return
            
            filename = parts[1]
            # Resolve relative paths from current working directory
            if not os.path.isabs(filename):
                filepath = os.path.join(self.shell_handler.cwd, filename)
            else:
                filepath = filename
            
            # Check if editor is already open
            if self.nano_editor and self.nano_editor.window.winfo_exists():
                self.output.insert("end", "Editor is already open. Close it first.\n", "error")
                self.prompt()
                return
            
            # Launch the editor
            self.output.insert("end", f"Opening nano editor: {filepath}\n", "mode_change")
            self.nano_editor = NanoEditor(self.root, filepath, self._on_editor_closed)
            
        except Exception as e:
            self.output.insert("end", f"Error launching editor: {str(e)}\n", "error")
            self.prompt()
    
    def _on_editor_closed(self):
        """Callback when nano editor is closed."""
        self.nano_editor = None
        self.output.insert("end", "Editor closed.\n", "mode_change")
        self.prompt()

if __name__ == "__main__":
    try:
        app = TerminalApp()
        app.root.mainloop()
    except Exception as e:
        print(f"Terminal crashed: {e}")
