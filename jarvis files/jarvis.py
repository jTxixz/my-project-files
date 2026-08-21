import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, simpledialog
import threading
import math
import os
import subprocess
import datetime
import json
import re
import time
import sys
import random



# ─── Voice / Speech ─────────────────────────────────────────────────────────
try:
    import speech_recognition as sr
    SPEECH_AVAILABLE = True
except ImportError:
    SPEECH_AVAILABLE = False

# ─── Gemini AI ───────────────────────────────────────────────────────────────
GENAI_SDK = None
GENAI_IMPORT_ERROR = None
try:
    from google import genai as genai_new
    GENAI_SDK = "google-genai"
    GEMINI_AVAILABLE = True
except ImportError as exc:
    GENAI_IMPORT_ERROR = exc
    try:
        import google.generativeai as genai_legacy
        GENAI_SDK = "google-generativeai"
        GEMINI_AVAILABLE = True
    except ImportError as legacy_exc:
        GENAI_IMPORT_ERROR = legacy_exc
        GEMINI_AVAILABLE = False

# ─── Math ────────────────────────────────────────────────────────────────────
import sympy
from sympy import *
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations, implicit_multiplication_application
)


# `from sympy import *` shadows stdlib `re` with sympy's Re() function — restore it:
import re

# ═══════════════════════════════════════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════════════════════════════════════
NOTES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jarvis_notes.json")
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jarvis_config.json")


def load_app_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return {}


def save_app_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def get_saved_api_key():
    env_key = os.getenv("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key
    config = load_app_config()
    return str(config.get("gemini_api_key", "")).strip()


def set_saved_api_key(api_key):
    config = load_app_config()
    config["gemini_api_key"] = api_key.strip()
    save_app_config(config)


# ── JARVIS voice ───────────────────────────────────────
JARVIS_VOICE   = "Daniel"     # Daniel is the classic British Jarvis-like voice on macOS
JARVIS_RATE    = 190          # words per minute (slightly adjusted for clarity)
VOICE_ENABLED  = True         # TTS on by default

# ─── Colour palette ──────────────────────────────────────────────────────────
BG_DARK   = "#050d1a"
BG_MID    = "#081428"
BG_PANEL  = "#0a1f3d"
ACCENT    = "#00c8ff"
ACCENT2   = "#0066ff"
ACCENT3   = "#00ff88"
WARN      = "#ff6b35"
LISTEN    = "#ff2266"    # red-pink for listening state
TEXT_MAIN = "#e8f4ff"
TEXT_DIM  = "#4a7fa5"
GOLD      = "#f0b429"

FONT_HUD   = ("Courier New", 10)
FONT_TITLE = ("Courier New", 20, "bold")
FONT_MONO  = ("Courier New", 10)
FONT_INPUT = ("Courier New", 12)

# ═══════════════════════════════════════════════════════════════════════════════
#  MAC APP MAP
# ═══════════════════════════════════════════════════════════════════════════════
MAC_APPS = {
    "safari": "Safari", "chrome": "Google Chrome",
    "finder": "Finder", "note": "Notes", "reminders": "Reminders",
    "calendar": "Calendar", "contacts": "Contacts", "mail": "Mail",
    "messages": "Messages", "facetime": "FaceTime",
    "terminal": "Terminal",
    "vscode": "Visual Studio Code", "vs code": "Visual Studio Code",
    "antigravity": "Antigravity","cursor": "Cursor","windsurf":"Windsurf",
    "xcode": "Xcode","mysqlworkbench":"MySQL Workbench",
    "photos": "Photos", "quicktime": "QuickTime Player",
    "system preferences": "System Preferences",
    "system settings": "System Settings",
    "activity monitor": "Activity Monitor",
    "calculator": "Calculator", "textedit": "TextEdit",
    "preview": "Preview", "app store": "App Store",
    "word": "Microsoft Word", "excel": "Microsoft Excel",
    "powerpoint": "Microsoft PowerPoint",
    "page": "Pages", "number": "Numbers", "key": "Keynote",
    "discord": "Discord",
    "zoom": "Zoom","snapchat":"Snapchat","viber":"Viber",
    "telegram": "Telegram","apple tv":"tv","roblox":"Roblox","hotspot":"Hotspot Shield"
}

#  VOICE ENGINE  (macOS `say` command — zero extra deps)

class VoiceEngine:
    def __init__(self):
        self._speaking = False
        self._proc = None

    def speak(self, text: str, blocking=False):
        """Speak text using macOS built-in TTS."""
        if not VOICE_ENABLED:
            return
        # strip markdown-ish chars so they don't read aloud
        clean = re.sub(r"[*_`#\|┌┐└┘─│►▶●◐◓◑◒⬡⚙✅❌📝🗑️🔢💻⏰❓🔍⚡🕐📅❓⚠️]", "", text)
        clean = re.sub(r"\n+", ". ", clean)
        clean = re.sub(r"\s{2,}", " ", clean).strip()
        if not clean:
            return
        # truncate very long AI answers to avoid minutes of speech
        if len(clean) > 600:
            clean = clean[:600] + "... and so on."
        threading.Thread(target=self._say, args=(clean,), daemon=True).start()

    def _say(self, text: str):
        self._speaking = True
        try:
            # kill any ongoing speech first
            if self._proc and self._proc.poll() is None:
                self._proc.terminate()
            self._proc = subprocess.Popen(
                ["say", "-v", JARVIS_VOICE, "-r", str(JARVIS_RATE), text]
            )
            self._proc.wait()
        except Exception as e:
            print(f"[TTS error] {e}")
        finally:
            self._speaking = False

    def stop(self):
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()

# ═══════════════════════════════════════════════════════════════════════════════
#  SPEECH RECOGNIZER
# ═══════════════════════════════════════════════════════════════════════════════
class SpeechListener:
    def __init__(self):
        self.available = SPEECH_AVAILABLE
        if self.available:
            self.recognizer = sr.Recognizer()
            self.recognizer.energy_threshold      = 300
            self.recognizer.dynamic_energy_threshold = True
            self.recognizer.pause_threshold       = 0.8
        self._listening     = False
        self._continuous    = False
        self._stop_event    = threading.Event()

    # ── single-shot listen ─────────────────────────────────────────────────
    def listen_once(self, on_result, on_error, on_status):
        if not self.available:
            on_error("SpeechRecognition not installed.")
            return
        threading.Thread(
            target=self._do_listen,
            args=(on_result, on_error, on_status, False),
            daemon=True
        ).start()

    # ── continuous / wake-word mode ────────────────────────────────────────
    def start_continuous(self, on_result, on_error, on_status):
        if not self.available:
            on_error("SpeechRecognition not installed.")
            return
        self._continuous  = True
        self._stop_event.clear()
        threading.Thread(
            target=self._continuous_loop,
            args=(on_result, on_error, on_status),
            daemon=True
        ).start()

    def stop_continuous(self):
        self._continuous = False
        self._stop_event.set()

    # ── internal ───────────────────────────────────────────────────────────
    def _do_listen(self, on_result, on_error, on_status, loop=False):
        try:
            with sr.Microphone() as source:
                on_status("calibrating")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.6)
                on_status("listening")
                audio = self.recognizer.listen(source, timeout=8, phrase_time_limit=12)
            on_status("processing")
            text = self.recognizer.recognize_google(audio)
            on_result(text)
        except sr.WaitTimeoutError:
            on_error("No speech detected. Try again.")
        except sr.UnknownValueError:
            on_error("I didn't catch that. Please speak clearly.")
        except sr.RequestError as e:
            on_error(f"Speech service error: {e}")
        except Exception as e:
            on_error(f"Mic error: {e}")
        finally:
            on_status("idle")

    def _continuous_loop(self, on_result, on_error, on_status):
        while self._continuous and not self._stop_event.is_set():
            self._do_listen(on_result, on_error, on_status, loop=True)
            if self._stop_event.wait(timeout=0.3):
                break
        on_status("idle")

# ═══════════════════════════════════════════════════════════════════════════════
#  NOTES MANAGER
# ═══════════════════════════════════════════════════════════════════════════════
class NotesManager:
    def __init__(self):
        self.notes = []
        self._load()

    def _load(self):
        if os.path.exists(NOTES_FILE):
            try:
                with open(NOTES_FILE, "r") as f:
                    self.notes = json.load(f)
            except Exception:
                self.notes = []

    def _save(self):
        with open(NOTES_FILE, "w") as f:
            json.dump(self.notes, f, indent=2)

    def add(self, content):
        note = {"id": len(self.notes) + 1, "content": content,
                "created": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        self.notes.append(note)
        self._save()
        return note

    def list_notes(self):
        return self.notes

    def delete(self, note_id):
        prev = len(self.notes)
        self.notes = [n for n in self.notes if n["id"] != note_id]
        self._save()
        return len(self.notes) < prev

    def search(self, query):
        q = query.lower()
        return [n for n in self.notes if q in n["content"].lower()]

# ═══════════════════════════════════════════════════════════════════════════════
#  MATH ENGINE
# ═══════════════════════════════════════════════════════════════════════════════
class MathEngine:
    TRANSFORMS = standard_transformations + (implicit_multiplication_application,)
    WORD_OPERATORS = [
        (r"\bpower off\b", "**"),
        (r"\bto the power of\b", "**"),
        (r"\bto the power\b", "**"),
        (r"\braised to the power of\b", "**"),
        (r"\braised to\b", "**"),
        (r"\bpower of\b", "**"),
        (r"\bgreater than or equal to\b", ">="),
        (r"\bless than or equal to\b", "<="),
        (r"\bgreater than\b", ">"),
        (r"\bless than\b", "<"),
        (r"\bmore than\b", ">"),
        (r"\bfewer than\b", "<"),
        (r"\bnot equal to\b", "!="),
        (r"\bmultiplied by\b", "*"),
        (r"\btimes\b", "*"),
        (r"\bdivided by\b", "/"),
        (r"\bover\b", "/"),
        (r"\bplus\b", "+"),
        (r"\bminus\b", "-"),
        (r"\bmodulo\b", "%"),
        (r"\bmod\b", "%"),
    ]
    NUMBER_WORDS = {
        "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
        "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
        "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
        "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
        "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
        "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    }
    SCALE_WORDS = {"hundred": 100, "thousand": 1000, "million": 1000000}
    FRACTION_WORDS = {
        "half": 2, "halves": 2,
        "third": 3, "thirds": 3,
        "quarter": 4, "quarters": 4,
        "fourth": 4, "fourths": 4,
        "fifth": 5, "fifths": 5,
        "sixth": 6, "sixths": 6,
        "seventh": 7, "sevenths": 7,
        "eighth": 8, "eighths": 8,
        "ninth": 9, "ninths": 9,
        "tenth": 10, "tenths": 10,
    }

    @staticmethod
    def _words_to_number(tokens):
        total = 0
        current = 0
        used = False
        for token in tokens:
            if token in MathEngine.NUMBER_WORDS:
                current += MathEngine.NUMBER_WORDS[token]
                used = True
            elif token == "and":
                continue
            elif token in MathEngine.SCALE_WORDS:
                scale = MathEngine.SCALE_WORDS[token]
                current = max(current, 1) * scale
                if scale >= 1000:
                    total += current
                    current = 0
                used = True
            else:
                return None
        if not used:
            return None
        return str(total + current)

    @staticmethod
    def _normalize_fraction_words(expr: str) -> str:
        expr = re.sub(r"\bone half\b", "(1/2)", expr)
        expr = re.sub(r"\ba half\b", "(1/2)", expr)
        expr = re.sub(r"\bone quarter\b", "(1/4)", expr)
        expr = re.sub(r"\bone fourth\b", "(1/4)", expr)
        expr = re.sub(r"\bthree quarters\b", "(3/4)", expr)

        number_words = "|".join(sorted(MathEngine.NUMBER_WORDS.keys(), key=len, reverse=True))
        fraction_words = "|".join(sorted(MathEngine.FRACTION_WORDS.keys(), key=len, reverse=True))

        def repl(match):
            num = MathEngine.NUMBER_WORDS.get(match.group(1), None)
            den = MathEngine.FRACTION_WORDS.get(match.group(2), None)
            if num is None or den is None:
                return match.group(0)
            return f"({num}/{den})"

        return re.sub(rf"\b({number_words})\s+({fraction_words})\b", repl, expr)

    @staticmethod
    def _extract_number(text: str):
        cleaned = MathEngine.normalize_expression(text)
        m = re.search(r"-?\d+(?:\.\d+)?(?:/\d+(?:\.\d+)?)?", cleaned)
        return m.group(0) if m else None

    @staticmethod
    def _handle_geometry(expr: str):
        patterns = [
            (r"area of (?:a )?circle(?: with)? radius ([\w\s./+-]+)$",
             lambda r: f"Area of circle with radius {r} = {simplify(pi * parse_expr(r, transformations=MathEngine.TRANSFORMS)**2)}"),
            (r"circumference of (?:a )?circle(?: with)? radius ([\w\s./+-]+)$",
             lambda r: f"Circumference of circle with radius {r} = {simplify(2 * pi * parse_expr(r, transformations=MathEngine.TRANSFORMS))}"),
            (r"area of (?:a )?square(?: with)? side ([\w\s./+-]+)$",
            lambda s: f"Area of square with side {s} = {simplify(parse_expr(s, transformations=MathEngine.TRANSFORMS)**2)}"),
            (r"perimeter of (?:a )?square(?: with)? side ([\w\s./+-]+)$",
             lambda s: f"Perimeter of square with side {s} = {simplify(4 * parse_expr(s, transformations=MathEngine.TRANSFORMS))}"),
            (r"area of (?:a )?rectangle(?: with)? (?:length )?([\w\s./+-]+)\s+(?:and|by)\s+(?:width )?([\w\s./+-]+)$",
             lambda l, w: f"Area of rectangle = {simplify(parse_expr(l, transformations=MathEngine.TRANSFORMS) * parse_expr(w, transformations=MathEngine.TRANSFORMS))}"),
            (r"perimeter of (?:a )?rectangle(?: with)? (?:length )?([\w\s./+-]+)\s+(?:and|by)\s+(?:width )?([\w\s./+-]+)$",
             lambda l, w: f"Perimeter of rectangle = {simplify(2 * (parse_expr(l, transformations=MathEngine.TRANSFORMS) + parse_expr(w, transformations=MathEngine.TRANSFORMS)))}"),
            (r"area of (?:a )?triangle(?: with)? base ([\w\s./+-]+)\s+(?:and )?height ([\w\s./+-]+)$",
             lambda b, h: f"Area of triangle = {simplify(parse_expr(b, transformations=MathEngine.TRANSFORMS) * parse_expr(h, transformations=MathEngine.TRANSFORMS) / 2)}"),
            (r"volume of (?:a )?cube(?: with)? side ([\w\s./+-]+)$",
            lambda s: f"Volume of cube = {simplify(parse_expr(s, transformations=MathEngine.TRANSFORMS)**3)}"),
            (r"volume of (?:a )?sphere(?: with)? radius ([\w\s./+-]+)$",
             lambda r: f"Volume of sphere = {simplify(4 * pi * parse_expr(r, transformations=MathEngine.TRANSFORMS)**3 / 3)}"),
            (r"volume of (?:a )?cylinder(?: with)? radius ([\w\s./+-]+)\s+(?:and )?height ([\w\s./+-]+)$",
             lambda r, h: f"Volume of cylinder = {simplify(pi * parse_expr(r, transformations=MathEngine.TRANSFORMS)**2 * parse_expr(h, transformations=MathEngine.TRANSFORMS))}"),
        ]

        for pattern, handler in patterns:
            m = re.search(pattern, expr, re.I)
            if m:
                return handler(*m.groups())
        return None

    @staticmethod
    def normalize_expression(expression: str) -> str:
        expr = expression.lower().strip()
        expr = expr.replace("^", "**")

        filler_patterns = [
            r"^\s*what(?:'s| is)\s+",
            r"^\s*compute\s+",
            r"^\s*calculate\s+",
            r"^\s*evaluate\s+",
            r"^\s*how much is\s+",
            r"^\s*can you (?:calculate|solve|evaluate)\s+",
            r"^\s*please\s+",
            r"^\s*find\s+",
        ]
        for pattern in filler_patterns:
            expr = re.sub(pattern, "", expr, flags=re.I)

        expr = expr.replace("pie", "pi")
        expr = re.sub(r"\bopen parenthesis\b", "(", expr)
        expr = re.sub(r"\bclose parenthesis\b", ")", expr)
        expr = re.sub(r"\bleft parenthesis\b", "(", expr)
        expr = re.sub(r"\bright parenthesis\b", ")", expr)
        expr = re.sub(r"\bsquare root of\s+([a-z0-9().+\-*/\s]+)", r"sqrt(\1)", expr)
        expr = re.sub(r"\bcube root of\s+([a-z0-9().+\-*/\s]+)", r"cbrt(\1)", expr)
        expr = re.sub(r"\bproduct of\s+(.+?)\s+and\s+(.+)$", r"(\1) * (\2)", expr)
        expr = re.sub(r"\b([a-z0-9)]+)\s+squared\b", r"(\1)**2", expr)
        expr = re.sub(r"\b([a-z0-9)]+)\s+cubed\b", r"(\1)**3", expr)
        expr = re.sub(r"\b([a-z])\s+to the power of\s+([a-z0-9]+)\b", r"\1**\2", expr)
        expr = MathEngine._normalize_fraction_words(expr)

        for pattern, repl in MathEngine.WORD_OPERATORS:
            expr = re.sub(pattern, f" {repl} ", expr)

        expr = re.sub(r"\bequals\b", "=", expr)
        expr = re.sub(r"\bis\s+([^\n]+?)\s+(>=|<=|>|<|!=|=)\s+([^\n]+)$", r"\1 \2 \3", expr)

        tokens = expr.split()
        converted = []
        i = 0
        while i < len(tokens):
            if tokens[i] in MathEngine.NUMBER_WORDS or tokens[i] in MathEngine.SCALE_WORDS:
                j = i
                while j < len(tokens) and (
                    tokens[j] in MathEngine.NUMBER_WORDS
                    or tokens[j] in MathEngine.SCALE_WORDS
                    or tokens[j] == "and"
                ):
                    j += 1
                maybe_number = MathEngine._words_to_number(tokens[i:j])
                if maybe_number is not None:
                    converted.append(maybe_number)
                    i = j
                    continue
            converted.append(tokens[i])
            i += 1

        expr = " ".join(converted)
        expr = re.sub(r"\bpi\b", "pi", expr)
        expr = re.sub(r"\s+", " ", expr).strip(" ?.")
        return expr

    @staticmethod
    def solve(expression: str) -> str:
        expr = MathEngine.normalize_expression(expression)

        geometry_result = MathEngine._handle_geometry(expr)
        if geometry_result:
            return geometry_result

        # comparison
        m = re.search(r"(.+?)\s*(>=|<=|>|<|!=)\s*(.+)", expr)
        if m:
            left = simplify(parse_expr(m.group(1).strip(), transformations=MathEngine.TRANSFORMS))
            right = simplify(parse_expr(m.group(3).strip(), transformations=MathEngine.TRANSFORMS))
            op = m.group(2)
            checks = {
                ">": left > right,
                "<": left < right,
                ">=": left >= right,
                "<=": left <= right,
                "!=": left != right,
            }
            return f"Comparison: {left} {op} {right} = {checks[op]}"

        # derivative
        m = re.search(r"d(?:erivative|iff)?(?:\s+of)?\s+(.*?)\s+(?:wrt|with\s+respect\s+to|d/d)\s*(\w)", expr, re.I)
        if m:
            f_str, var = m.group(1), m.group(2)
            v = symbols(var); f = parse_expr(f_str, transformations=MathEngine.TRANSFORMS)
            return f"d/d{var}({f_str}) = {diff(f, v)}"

        # integral (indefinite)
        m = re.search(r"integrat(?:e|ion)(?:\s+of)?\s+(.*?)(?:\s+d(\w))?$", expr, re.I)
        if m:
            f_str = m.group(1); var = m.group(2) or "x"
            v = symbols(var); f = parse_expr(f_str, transformations=MathEngine.TRANSFORMS)
            return f"∫({f_str}) d{var} = {integrate(f, v)} + C"

        # definite integral
        m = re.search(r"integrat(?:e|ion)\s+(.*?)\s+from\s+([\d.\-]+)\s+to\s+([\d.\-]+)", expr, re.I)
        if m:
            f_str, a, b = m.group(1), m.group(2), m.group(3)
            v = symbols("x"); f = parse_expr(f_str, transformations=MathEngine.TRANSFORMS)
            return f"∫[{a},{b}] ({f_str}) dx = {integrate(f, (v, float(a), float(b)))}"

        # limit
        m = re.search(r"limit\s+of\s+(.*?)\s+as\s+(\w)\s*(?:->|→|approaches)\s*([\w.\-]+)", expr, re.I)
        if m:
            f_str, var, pt = m.group(1), m.group(2), m.group(3)
            v = symbols(var); f = parse_expr(f_str, transformations=MathEngine.TRANSFORMS)
            return f"lim({var}→{pt}) [{f_str}] = {limit(f, v, parse_expr(pt))}"

        # solve equation
        m = re.search(r"solve\s+(.*)", expr, re.I)
        if m:
            eq_str = m.group(1)
            vars_found = [c for c in set(re.findall(r"\b[a-zA-Z]\b", eq_str)) if c not in ("e","i")]
            syms = {v: symbols(v) for v in vars_found}
            if "=" in eq_str:
                l, r = eq_str.split("=", 1)
                eq = Eq(parse_expr(l.strip(), local_dict=syms, transformations=MathEngine.TRANSFORMS),
                        parse_expr(r.strip(), local_dict=syms, transformations=MathEngine.TRANSFORMS))
            else:
                eq = Eq(parse_expr(eq_str, local_dict=syms, transformations=MathEngine.TRANSFORMS), 0)
            sv = list(syms.values())[0] if syms else symbols("x")
            return f"Solution for {sv}: {solve(eq, sv)}"

        # matrix
        m = re.search(r"matrix\s+(.*)", expr, re.I)
        if m:
            try:
                mat = Matrix(eval(m.group(1).replace("determinant","").strip()))
                det = mat.det()
                inv = mat.inv() if det != 0 else "singular"
                return f"Matrix: {mat}\nDeterminant: {det}\nInverse: {inv}"
            except Exception as me:
                return f"Matrix error: {me}"

        # safe eval fallback
        clean = expr.replace("^", "**")
        safe = {"__builtins__": {}, "sqrt": math.sqrt, "sin": math.sin,
                "cos": math.cos, "tan": math.tan, "log": math.log,
                "log10": math.log10, "log2": math.log2, "pi": math.pi,
                "e": math.e, "abs": abs, "round": round, "pow": pow,
                "factorial": math.factorial, "floor": math.floor,
                "ceil": math.ceil, "exp": math.exp, "asin": math.asin,
                "acos": math.acos, "atan": math.atan, "atan2": math.atan2,
                "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
                "degrees": math.degrees, "radians": math.radians,
                "gcd": math.gcd, "inf": math.inf, "cbrt": lambda x: x ** (1/3)}
        try:
            symbolic = simplify(parse_expr(clean, transformations=MathEngine.TRANSFORMS))
            return str(symbolic)
        except Exception:
            try:
                result = eval(clean, safe)
                if isinstance(result, float) and result == int(result):
                    return str(int(result))
                return str(round(result, 10)) if isinstance(result, float) else str(result)
            except SyntaxError:
                return "Expression is incomplete or invalid. Please check your input and try again."
            except ZeroDivisionError:
                return "Cannot divide by zero."
            except Exception as e2:
                return f"Could not evaluate: {e2}"

# ═══════════════════════════════════════════════════════════════════════════════
#  COMMAND ROUTER
# ═══════════════════════════════════════════════════════════════════════════════
HELP_TEXT = """
J.A.R.V.I.S — CAPABILITY MATRIX

APP CONTROL
"Open Safari / Telegram / Terminal / VS Code / Antigravity / Windsurf / Cursor / MySQL Workbench / Xcode / Zoom.us..."
"Close Finder"

NOTES
"Note: Meeting at 3pm tomorrow"
"Remember that the API key is XYZ"
"Show my notes"  /  "List notes"
"Delete note 3"  /  "Search notes for API"

MATH & CALCULATIONS
"Calculate 2 to the power 32"
"Solve x squared minus 5x plus 6 equals 0"
"Area of a circle radius 5"
"Perimeter of a rectangle 8 by 3"
"Volume of a sphere radius 4"
"Is 7 greater than 3?"
"One half plus three quarters"
"Derivative of x cubed wrt x"
"Integrate sine x dx"
"Integrate x squared from 0 to 5"
"Limit of sine x over x as x approaches 0"

INFORMATION
"What time is it?"  /  "What is the date?"
"System info"

AI (Gemini)
Ask anything — science, code, writing, ideas...

VOICE
Click MIC for one-shot voice command
Click AUTO LISTEN for hands-free continuous mode
Click MUTE to toggle JARVIS voice on/off

MISC
"Clear chat"  /  "Help"
"Shutdown"
"""

class CommandRouter:
    def __init__(self, notes_mgr, math_eng):
        self.notes = notes_mgr
        self.math  = math_eng

    def detect_intent(self, text: str):
        t = text.lower().strip()
        t_norm = re.sub(r"[^\w\s]", " ", t)
        t_norm = re.sub(r"\s+", " ", t_norm).strip()
        math_expr = MathEngine.normalize_expression(text)

        quit_patterns = [
            r"\bquit\b",
            r"\bexit\b",
            r"\bgood\s*bye\b",
            r"\bbye\b",
            r"\bshutdown\b",
            r"\bshut\s*it\s*down\b",
            r"\bshut\s*down\b",
            r"\bclose\s+jarvis\b",
            r"\bclose\s+jarvis\s+down\b",
            r"\bturn\s+off(?:\s+jarvis)?\b",
            r"\bturnoff(?:\s+jarvis)?\b",
        ]
        if any(re.search(p, t_norm) for p in quit_patterns):
            return ("quit", None)

        m = re.search(r"\b(?:open|launch|start|run)\b\s+([\w\s]+)", t)
        if m: return ("open_app", m.group(1).strip().rstrip("."))

        m = re.search(r"\b(?:close|quit|kill)\b\s+([\w\s]+)", t)
        if m: return ("close_app", m.group(1).strip())

        m = re.search(r"\b(?:note|remember|save|write\s+down|jot)\b(?:\s+(?:that|this|down))?\s*[:\-]?\s*(.*)", t)
        if m and len(m.group(1).strip()) > 0: return ("add_note", m.group(1).strip())

        if re.search(r"\b(?:list|show|display|read)\b.*\bnotes?\b", t): return ("list_notes", None)

        m = re.search(r"\b(?:delete|remove|erase)\b.*\bnote\b.*?(\d+)", t)
        if m: return ("delete_note", int(m.group(1)))

        m = re.search(r"\bsearch\b.*\bnotes?\b.*?(?:for)?\s*(.*)", t)
        if m and m.group(1).strip(): return ("search_notes", m.group(1).strip())

        math_kws = ["calculate","compute","what is","solve","evaluate",
                    "derivative","integral","integrate","limit","matrix",
                    "differentiate","how much is","what's","equals",
                    "area","perimeter","circumference","volume","fraction",
                    "rational","square root","cube root","power","product",
                    "greater than","less than"]
        if any(k in t for k in math_kws):
            return ("calculate", text)

        if re.match(r"^[\d\s\+\-\*\/\^\(\)\.\%\!]+(?:sqrt|sin|cos|tan|log|pi|e)?[\d\s\+\-\*\/\^\(\)\.\%\!]*$", t):
            return ("calculate", t)

        natural_math_patterns = [
            r"\b\d+\s*(?:\+|-|\*|/|%|\*\*)\s*\d+",
            r"\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand)\b",
            r"\b(?:plus|minus|times|multiplied|divided|over|mod|modulo|power|squared|cubed|sqrt|square root|cube root|product|fraction|half|quarter|third|greater than|less than|area|perimeter|circumference|volume|radius|diameter|base|height)\b",
            r"\b[a-z]\s*(?:\+|-|\*|/|=|\*\*)\s*[a-z0-9]",
        ]
        if any(re.search(pattern, t) for pattern in natural_math_patterns):
            math_symbols = set("+-*/%=()^")
            if any(ch in math_expr for ch in math_symbols) or re.search(r"\b(?:sqrt|sin|cos|tan|log)\b", math_expr):
                return ("calculate", text)


        if re.search(r"\b(?:what(?:'s| is) the (?:time|date|day))\b", t): return ("datetime", None)
        if re.search(r"\b(?:system\s+info|who\s+am\s+i|username|computer)\b", t): return ("system_info", None)
        if re.search(r"\bhelp\b|\bwhat can you do\b|\bcapabilities\b", t): return ("help", None)
        if re.search(r"\bclear\b.*(chat|screen|history)", t): return ("clear", None)

        return ("ai", text)

    def handle(self, text: str):
        intent, payload = self.detect_intent(text)

        if intent == "open_app":   return self._open_app(payload)
        if intent == "close_app":  return self._close_app(payload)

        if intent == "add_note":
            n = self.notes.add(payload)
            return f"Note {n['id']} saved at {n['created']}. Content: {payload}"

        if intent == "list_notes":
            all_n = self.notes.list_notes()
            if not all_n: return "No notes saved yet. Say note colon your text to add one."
            lines = ["Your Notes:\n"]
            for n in all_n:
                lines.append(f"  [{n['id']}] {n['created']}\n      {n['content']}\n")
            return "\n".join(lines)

        if intent == "delete_note":
            return f"Note {payload} deleted." if self.notes.delete(payload) else f"Note {payload} not found."

        if intent == "search_notes":
            found = self.notes.search(payload)
            if not found: return f"No notes found matching {payload}."
            return f"Found {len(found)} note(s):\n" + "\n".join(f"  [{n['id']}] {n['content']}" for n in found)

        if intent == "calculate":
            try:    return f"Result: {self.math.solve(payload)}"
            except Exception as e: return f"Math error: {e}"

        if intent == "datetime":
            now = datetime.datetime.now()
            return f"Time: {now.strftime('%I:%M %p')}. Date: {now.strftime('%A, %B %d, %Y')}."

        if intent == "system_info":
            return (f"User: {os.getenv('USER','Unknown')}. "
                    f"Host: {os.uname().nodename}. "
                    f"Python: {sys.version.split()[0]}.")


        if intent == "help":  return HELP_TEXT
        if intent == "clear": return "__CLEAR__"
        if intent == "quit":  return "__QUIT__"
        return "__AI__"

    def _open_app(self, hint):
        h = hint.lower()
        name = next((v for k,v in MAC_APPS.items() if k in h), hint.title())
        try:
            subprocess.Popen(["open", "-a", name])
            return f"Opening {name} now, sir."
        except Exception as e:
            return f"Could not open {name}: {e}"

    def _close_app(self, hint):
        h = hint.lower()
        name = next((v for k,v in MAC_APPS.items() if k in h), hint.title())
        try:
            subprocess.run(["osascript", "-e", f'quit app "{name}"'])
            return f"{name} has been closed."
        except Exception as e:
            return f"Could not close {name}: {e}"

# ═══════════════════════════════════════════════════════════════════════════════
#  GEMINI CLIENT
# ═══════════════════════════════════════════════════════════════════════════════
class GeminiClient:
    SYSTEM = (
        "You are J.A.R.V.I.S., the AI assistant created by Tony Stark. "
        "You are brilliant, precise, and slightly witty. Always address the user "
        "as 'sir' or 'ma'am'. Responses should be clear and concise. "
        "Use bullet points for longer answers. Never break character."
    )
    def __init__(self, api_key):
        self._client = None
        self._api_key = api_key
        self._history = []
        self.last_error = None
        if GEMINI_AVAILABLE and api_key:
            try:
                if GENAI_SDK == "google-genai":
                    self._client = genai_new.Client(api_key=api_key)
                elif GENAI_SDK == "google-generativeai":
                    genai_legacy.configure(api_key=api_key)
                    self._client = genai_legacy.GenerativeModel(
                        model_name="gemini-1.5-flash",
                        system_instruction=self.SYSTEM,
                    )
            except Exception as e:
                print(f"Gemini init error: {e}")
                self.last_error = str(e)
                self._client = None
        elif not GEMINI_AVAILABLE:
            self.last_error = (
                f"Gemini SDK not installed: {GENAI_IMPORT_ERROR}"
                if GENAI_IMPORT_ERROR else
                "Gemini SDK not installed."
            )
        elif not api_key:
            self.last_error = "No API key provided."

    @property
    def ready(self): return self._client is not None

    def ask(self, prompt):
        if not self.ready:
            reason = f" Details: {self.last_error}" if self.last_error else ""
            return (
                "Gemini AI not configured. Please enter your API key via the API KEY button."
                f"{reason}"
            )
        try:
            if GENAI_SDK == "google-genai":
                self._history.append({"role": "user", "parts": [{"text": prompt}]})
                response = self._client.models.generate_content(
                    model="gemini-2.0-flash",
                    contents=self._history,
                    config=genai_new.types.GenerateContentConfig(
                        system_instruction=self.SYSTEM,
                        max_output_tokens=1024,
                    )
                )
                reply = response.text
                self._history.append({"role": "model", "parts": [{"text": reply}]})
                # keep history from growing too large
                if len(self._history) > 40:
                    self._history = self._history[-40:]
            else:
                history_lines = []
                for item in self._history[-20:]:
                    role = item["role"].upper()
                    text = item["parts"][0]["text"]
                    history_lines.append(f"{role}: {text}")
                composite_prompt = "\n".join(history_lines + [f"USER: {prompt}"])
                response = self._client.generate_content(composite_prompt)
                reply = getattr(response, "text", "").strip()
                self._history.append({"role": "user", "parts": [{"text": prompt}]})
                self._history.append({"role": "model", "parts": [{"text": reply}]})
                if len(self._history) > 40:
                    self._history = self._history[-40:]
            return reply
        except Exception as e:
            self.last_error = str(e)
            return f"Gemini error: {e}"

# ═══════════════════════════════════════════════════════════════════════════════
#  ANIMATED HUD CANVAS
# ═══════════════════════════════════════════════════════════════════════════════
class HUDCanvas(tk.Canvas):
    def __init__(self, parent, w=210, h=190, **kw):
        super().__init__(parent, width=w, height=h, bg=BG_DARK,
                         highlightthickness=0, **kw)
        self.w, self.h = w, h
        self.angle  = 0
        self.pulse  = 0
        self.listen_mode = False
        self._draw()

    def _draw(self):
        self.delete("all")
        cx, cy = self.w//2, self.h//2
        r = min(cx, cy) - 8

        ring_col = LISTEN if self.listen_mode else ACCENT2
        arc_col  = LISTEN if self.listen_mode else ACCENT

        # rings
        self.create_oval(cx-r,    cy-r,    cx+r,    cy+r,    outline=ring_col, width=1)
        r2 = int(r*.78)
        self.create_oval(cx-r2,   cy-r2,   cx+r2,   cy+r2,   outline=arc_col,  width=1)
        r3 = int(r*.55)
        self.create_oval(cx-r3,   cy-r3,   cx+r3,   cy+r3,   outline=arc_col,  width=1)

        # spinning arcs
        s = self.angle % 360
        speed = 3 if self.listen_mode else 1.5
        self.create_arc(cx-r,  cy-r,  cx+r,  cy+r,  start=s,     extent=90,  outline=arc_col, width=3, style="arc")
        self.create_arc(cx-r,  cy-r,  cx+r,  cy+r,  start=s+180, extent=60,  outline=GOLD,    width=2, style="arc")
        if self.listen_mode:
            self.create_arc(cx-r2, cy-r2, cx+r2, cy+r2, start=s+90,  extent=120, outline=LISTEN,  width=2, style="arc")

        # crosshairs
        self.create_line(cx-r, cy, cx+r, cy, fill=ring_col, width=1)
        self.create_line(cx, cy-r, cx, cy+r, fill=ring_col, width=1)

        # pulse dot
        pr = 4 + 4*abs(math.sin(self.pulse))
        dot_col = LISTEN if self.listen_mode else ACCENT
        self.create_oval(cx-pr, cy-pr, cx+pr, cy+pr, fill=dot_col, outline="")

        # corner brackets
        for dx, dy in [(-1,-1),(1,-1),(-1,1),(1,1)]:
            x0, y0 = cx+dx*r, cy+dy*r
            self.create_line(x0, y0, x0-dx*14, y0, fill=arc_col, width=2)
            self.create_line(x0, y0, x0, y0-dy*14, fill=arc_col, width=2)

        # listening label
        if self.listen_mode:
            self.create_text(cx, cy+r+14, text="◉ LISTENING",
                            fill=LISTEN, font=("Courier New", 8, "bold"))

        self.angle += speed
        self.pulse += 0.1
        self.after(28, self._draw)

# ═══════════════════════════════════════════════════════════════════════════════
#  WAVEFORM CANVAS  (visual mic feedback)
# ═══════════════════════════════════════════════════════════════════════════════
class WaveformCanvas(tk.Canvas):
    def __init__(self, parent, w=220, h=40, **kw):
        super().__init__(parent, width=w, height=h, bg=BG_DARK,
                         highlightthickness=0, **kw)
        self.w, self.h = w, h
        self.active = False
        self._phase = 0
        self._draw()

    def _draw(self):
        self.delete("all")
        mid = self.h // 2
        if self.active:
            n = 30
            for i in range(n):
                x = int(i * self.w / n)
                amp = random.randint(2, mid-2) * abs(math.sin(self._phase + i*0.4))
                col = LISTEN
                self.create_line(x, mid-amp, x, mid+amp, fill=col, width=3)
            self._phase += 0.25
        else:
            # flat idle line
            self.create_line(0, mid, self.w, mid, fill=TEXT_DIM, width=1, dash=(4,6))
        self.after(50, self._draw)

# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN APPLICATION
# ═══════════════════════════════════════════════════════════════════════════════
class JARVISApp:
    GREETINGS = [
        "Good day, sir. All systems operational.",
        "Welcome back. How may I assist you today?",
        "Online and fully operational. What do you need?",
        "J.A.R.V.I.S. ready. All subsystems nominal.",
        "At your service. Awaiting your command.",
    ]

    def __init__(self):
        self.api_key    = get_saved_api_key()
        self.notes_mgr  = NotesManager()
        self.math_eng   = MathEngine()
        self.router     = CommandRouter(self.notes_mgr, self.math_eng)
        self.gemini     = GeminiClient(self.api_key)
        self.voice_eng  = VoiceEngine()
        self.listener   = SpeechListener()
        self.thinking   = False
        self.voice_on   = True
        self.continuous = False
        self._startup_api_prompted = False

        self._build_ui()
        self._post_greeting()
        self._start_status_loop()

    # ═══════════════════════════════════════════════════════════════════════
    #  UI BUILD
    # ═══════════════════════════════════════════════════════════════════════
    def _build_ui(self):
        self.root = tk.Tk()
        self.root.title("J.A.R.V.I.S — Stark Industries AI")
        self.root.geometry("1120x800")
        self.root.minsize(920, 660)
        self.root.configure(bg=BG_DARK)

        self._build_titlebar()
        main = tk.Frame(self.root, bg=BG_DARK)
        main.pack(fill="both", expand=True, padx=12, pady=(0,12))
        self._build_left_panel(main)
        self._build_right_panel(main)

        self.root.bind("<Return>", lambda e: self._send())
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── title bar ────────────────────────────────────────────────────────
    def _build_titlebar(self):
        bar = tk.Frame(self.root, bg=BG_PANEL, height=68)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        tk.Label(bar, text="⬡  J.A.R.V.I.S", font=FONT_TITLE,
                fg=ACCENT, bg=BG_PANEL).pack(side="left", padx=20, pady=10)
        tk.Label(bar, text="JUST A RATHER VERY INTELLIGENT SYSTEM",
                font=("Courier New", 8), fg=TEXT_DIM, bg=BG_PANEL
                ).pack(side="left")

        right = tk.Frame(bar, bg=BG_PANEL)
        right.pack(side="right", padx=14, pady=8)

        self.ai_lbl = tk.Label(right, text="● AI OFFLINE", font=FONT_HUD,
                            fg=WARN, bg=BG_PANEL)
        self.ai_lbl.pack(side="right", padx=10)

        self.clock_lbl = tk.Label(right, text="", font=FONT_HUD,
                                fg=ACCENT, bg=BG_PANEL)
        self.clock_lbl.pack(side="right", padx=10)

        tk.Button(right, text="⚙ API KEY", font=FONT_HUD,
                bg=BG_MID, fg=ACCENT, relief="flat", cursor="hand2",
                activebackground=BG_PANEL, activeforeground=GOLD,
                command=self._set_api_key).pack(side="right", padx=6)

        tk.Frame(self.root, bg=ACCENT2, height=2).pack(fill="x")

    # ── left panel ────────────────────────────────────────────────────────
    def _build_left_panel(self, parent):
        left = tk.Frame(parent, bg=BG_DARK, width=236)
        left.pack(side="left", fill="y", padx=(0,10), pady=10)
        left.pack_propagate(False)

        # HUD ring
        hf = tk.Frame(left, bg=BG_PANEL, highlightthickness=1, highlightbackground=ACCENT2)
        hf.pack(fill="x", pady=(0,8))
        self.hud = HUDCanvas(hf, w=234, h=190)
        self.hud.pack()

        # System status
        sf = tk.Frame(left, bg=BG_PANEL, highlightthickness=1, highlightbackground=ACCENT2)
        sf.pack(fill="x", pady=(0,8))
        tk.Label(sf, text="[ SYSTEM STATUS ]", font=FONT_HUD,
                fg=ACCENT, bg=BG_PANEL).pack(anchor="w", padx=10, pady=(6,4))
        self.status_vars = {}
        for name, col in [("POWER",ACCENT3),("AI CORE",WARN),("MIC",ACCENT3),
                        ("NOTES",ACCENT3),("MATH",ACCENT3)]:
            row = tk.Frame(sf, bg=BG_PANEL)
            row.pack(fill="x", padx=10, pady=1)
            tk.Label(row, text=name, font=FONT_HUD, fg=TEXT_DIM,
                    bg=BG_PANEL, width=10, anchor="w").pack(side="left")
            lbl = tk.Label(row, text="● ONLINE", font=FONT_HUD, fg=col, bg=BG_PANEL)
            lbl.pack(side="left")
            self.status_vars[name] = lbl

        # Update mic status
        if not SPEECH_AVAILABLE:
            self.status_vars["MIC"].config(text="● OFFLINE", fg=WARN)

        # Notes quick-view
        nf = tk.Frame(left, bg=BG_PANEL, highlightthickness=1, highlightbackground=ACCENT2)
        nf.pack(fill="both", expand=True)
        tk.Label(nf, text="[ NOTES ]", font=FONT_HUD, fg=ACCENT, bg=BG_PANEL
                ).pack(anchor="w", padx=10, pady=(6,4))
        self.notes_list = tk.Listbox(nf, bg=BG_DARK, fg=TEXT_MAIN, font=FONT_HUD,
                                    selectbackground=ACCENT2, relief="flat",
                                    borderwidth=0, highlightthickness=0)
        self.notes_list.pack(fill="both", expand=True, padx=6, pady=(0,4))
        br = tk.Frame(nf, bg=BG_PANEL)
        br.pack(fill="x", padx=6, pady=(0,6))
        tk.Button(br, text="ADD", font=FONT_HUD, bg=BG_MID, fg=ACCENT,
                relief="flat", cursor="hand2",
                command=self._quick_note).pack(side="left", expand=True, fill="x", padx=(0,2))
        tk.Button(br, text="DEL", font=FONT_HUD, bg=BG_MID, fg=WARN,
                relief="flat", cursor="hand2",
                command=self._quick_delete_note).pack(side="right", expand=True, fill="x")
        self._refresh_notes_list()

    # ── right panel ───────────────────────────────────────────────────────
    def _build_right_panel(self, parent):
        right = tk.Frame(parent, bg=BG_DARK)
        right.pack(side="right", fill="both", expand=True, pady=10)

        # Chat display
        cf = tk.Frame(right, bg=BG_PANEL, highlightthickness=1, highlightbackground=ACCENT2)
        cf.pack(fill="both", expand=True, pady=(0,8))
        tk.Label(cf, text="[ COMMUNICATION INTERFACE ]", font=FONT_HUD,
                fg=ACCENT, bg=BG_PANEL, anchor="w").pack(fill="x", padx=10, pady=(6,2))
        tk.Frame(cf, bg=ACCENT2, height=1).pack(fill="x", padx=10)

        self.chat = scrolledtext.ScrolledText(
            cf, font=FONT_MONO, bg=BG_DARK, fg=TEXT_MAIN,
            insertbackground=ACCENT, relief="flat", borderwidth=0,
            padx=12, pady=8, wrap="word", state="disabled")
        self.chat.pack(fill="both", expand=True, padx=4, pady=4)

        for tag, fg, fnt in [
            ("user",    GOLD,     ("Courier New",10,"bold")),
            ("jarvis",  ACCENT,   FONT_MONO),
            ("system",  TEXT_DIM, FONT_MONO),
            ("error",   WARN,     FONT_MONO),
            ("success", ACCENT3,  FONT_MONO),
            ("math",    ACCENT3,  ("Courier New",10,"bold")),
            ("voice",   LISTEN,   ("Courier New",10,"bold")),
        ]:
            self.chat.tag_configure(tag, foreground=fg, font=fnt)

        # Voice / waveform bar
        vbar = tk.Frame(right, bg=BG_PANEL, highlightthickness=1, highlightbackground=ACCENT2)
        vbar.pack(fill="x", pady=(0,6))

        self.wave = WaveformCanvas(vbar, w=300, h=38)
        self.wave.pack(side="left", padx=8, pady=4)

        self.mic_status_lbl = tk.Label(vbar, text="● MIC IDLE", font=FONT_HUD,
                                    fg=TEXT_DIM, bg=BG_PANEL)
        self.mic_status_lbl.pack(side="left", padx=8)

        # Voice control buttons
        vcol = tk.Frame(vbar, bg=BG_PANEL)
        vcol.pack(side="right", padx=8, pady=4)

        self.mic_btn = tk.Button(
            vcol, text="🎤 MIC", font=FONT_HUD,
            bg=BG_MID, fg=ACCENT, relief="flat", cursor="hand2",
            activebackground=LISTEN, activeforeground=TEXT_MAIN,
            width=10, command=self._voice_once)
        self.mic_btn.pack(side="left", padx=(0,4))

        self.auto_btn = tk.Button(
            vcol, text="⟳ AUTO LISTEN", font=FONT_HUD,
            bg=BG_MID, fg=ACCENT2, relief="flat", cursor="hand2",
            activebackground=LISTEN, activeforeground=TEXT_MAIN,
            width=14, command=self._toggle_continuous)
        self.auto_btn.pack(side="left", padx=(0,4))

        self.mute_btn = tk.Button(
            vcol, text="🔊 VOICE ON", font=FONT_HUD,
            bg=BG_MID, fg=ACCENT3, relief="flat", cursor="hand2",
            width=12, command=self._toggle_mute)
        self.mute_btn.pack(side="left")

        # Text input row
        inf = tk.Frame(right, bg=BG_PANEL, highlightthickness=1, highlightbackground=ACCENT2)
        inf.pack(fill="x", pady=(0,4))

        tk.Label(inf, text=" ›", font=("Courier New",16,"bold"),
                fg=ACCENT, bg=BG_PANEL).pack(side="left", padx=(8,0), pady=8)

        self.input_var = tk.StringVar()
        self.input_entry = tk.Entry(inf, textvariable=self.input_var,
                                    font=FONT_INPUT, bg=BG_DARK, fg=TEXT_MAIN,
                                    insertbackground=ACCENT, relief="flat", borderwidth=0)
        self.input_entry.pack(side="left", fill="x", expand=True, padx=8, pady=8)
        self.input_entry.focus()

        self.send_btn = tk.Button(inf, text="SEND ▶", font=FONT_HUD,
                                bg=ACCENT2, fg=TEXT_MAIN, relief="flat", cursor="hand2",
                                activebackground=ACCENT, activeforeground=BG_DARK,
                                width=10, command=self._send)
        self.send_btn.pack(side="right", padx=(0,8), pady=6)

        # Thinking indicator
        self.think_lbl = tk.Label(right, text="", font=FONT_HUD, fg=ACCENT, bg=BG_DARK)
        self.think_lbl.pack(anchor="e", padx=12)

        # Quick-action buttons
        self._build_quick_buttons(right)

    def _build_quick_buttons(self, parent):
        bf = tk.Frame(parent, bg=BG_DARK)
        bf.pack(fill="x", pady=(2,0))
        for label, cmd in [
            ("⏰ Time",    "what's the time?"),
            ("📝 Notes",   "list notes"),
            ("💻 System",  "system info"),
            ("❓ Help",    "help"),
            ("🗑️ Clear",  "clear chat"),
        ]:
            tk.Button(bf, text=label, font=FONT_HUD, bg=BG_PANEL, fg=ACCENT,
                    activebackground=ACCENT2, activeforeground=TEXT_MAIN,
                    relief="flat", cursor="hand2", padx=6, pady=4,
                    command=lambda c=cmd: self._quick_cmd(c)
                    ).pack(side="left", padx=(0,4))

    # ═══════════════════════════════════════════════════════════════════════
    #  SEND / PROCESS
    # ═══════════════════════════════════════════════════════════════════════
    def _send(self):
        text = self.input_var.get().strip()
        if not text or self.thinking:
            return
        self.input_var.set("")
        self._add_message("YOU", text, "user")
        threading.Thread(target=self._process, args=(text,), daemon=True).start()

    def _process(self, text: str, from_voice=False):
        self.thinking = True
        self._set_thinking(True)

        result = self.router.handle(text)

        if result == "__AI__":
            reply = self.gemini.ask(text)
            tag   = "jarvis"
        elif result == "__CLEAR__":
            self.root.after(0, self._clear_chat)
            self.thinking = False
            self._set_thinking(False)
            return
        elif result == "__QUIT__":
            farewell = "Shutting down. Goodbye, sir."
            self._add_message("J.A.R.V.I.S", farewell, "system")
            if self.voice_on:
                self.voice_eng.speak(farewell, blocking=True)
            self.root.after(500, self._on_close)
            return
        elif result.startswith("Result:") or result.startswith("∫") or result.startswith("d/d"):
            reply, tag = result, "math"
        elif "saved" in result.lower() or "opening" in result.lower() or "closed" in result.lower():
            reply, tag = result, "success"
            self.root.after(100, self._refresh_notes_list)
        elif "error" in result.lower() or "could not" in result.lower():
            reply, tag = result, "error"
        else:
            reply, tag = result, "jarvis"
            self.root.after(100, self._refresh_notes_list)

        self._add_message("J.A.R.V.I.S", reply, tag)
        if self.voice_on:
            self.voice_eng.speak(reply)

        self.thinking = False
        self._set_thinking(False)

    # ═══════════════════════════════════════════════════════════════════════
    #  VOICE COMMANDS
    # ═══════════════════════════════════════════════════════════════════════
    def _voice_once(self):
        if not SPEECH_AVAILABLE:
            self._add_message("J.A.R.V.I.S",
                "Speech recognition not available. Run: pip install SpeechRecognition pyaudio", "error")
            return
        self.listener.listen_once(
            on_result=self._on_voice_result,
            on_error=self._on_voice_error,
            on_status=self._on_voice_status
        )

    def _toggle_continuous(self):
        if not SPEECH_AVAILABLE:
            self._add_message("J.A.R.V.I.S",
                "Speech recognition not available.", "error")
            return
        if not self.continuous:
            self.continuous = True
            self.auto_btn.config(text="⏹ STOP LISTEN", fg=LISTEN, bg=BG_MID)
            self.hud.listen_mode = True
            self._add_message("J.A.R.V.I.S",
                "Continuous listening mode activated. I'm all ears, sir.", "voice")
            if self.voice_on:
                self.voice_eng.speak("Continuous listening mode activated. I am all ears, sir.")
            self.listener.start_continuous(
                on_result=self._on_voice_result,
                on_error=self._on_voice_error,
                on_status=self._on_voice_status
            )
        else:
            self.continuous = False
            self.auto_btn.config(text="⟳ AUTO LISTEN", fg=ACCENT2, bg=BG_MID)
            self.hud.listen_mode = False
            self.listener.stop_continuous()
            self._set_mic_status("idle")
            self._add_message("J.A.R.V.I.S",
                "Continuous listening stopped.", "system")

    def _toggle_mute(self):
        self.voice_on = not self.voice_on
        if self.voice_on:
            self.mute_btn.config(text="🔊 VOICE ON", fg=ACCENT3)
            self._add_message("J.A.R.V.I.S", "Voice output enabled.", "success")
            self.voice_eng.speak("Voice output enabled.")
        else:
            self.voice_eng.stop()
            self.mute_btn.config(text="🔇 MUTED", fg=WARN)
            self._add_message("J.A.R.V.I.S", "Voice output muted.", "system")

    def _on_voice_result(self, text: str):
        self.root.after(0, lambda: self._add_message("YOU (voice)", text, "voice"))
        threading.Thread(target=self._process, args=(text, True), daemon=True).start()

    def _on_voice_error(self, msg: str):
        self.root.after(0, lambda: self._add_message("J.A.R.V.I.S", msg, "error"))
        self.root.after(0, lambda: self._set_mic_status("idle"))

    def _on_voice_status(self, status: str):
        labels = {
            "calibrating": ("● CALIBRATING", GOLD),
            "listening":   ("◉ LISTENING",   LISTEN),
            "processing":  ("◐ PROCESSING",  ACCENT),
            "idle":        ("● MIC IDLE",     TEXT_DIM),
        }
        text, color = labels.get(status, ("● MIC IDLE", TEXT_DIM))
        self.root.after(0, lambda: self._set_mic_status(status, text, color))

    def _set_mic_status(self, status, text=None, color=None):
        active = status in ("listening", "calibrating")
        self.wave.active = active
        if text and color:
            self.mic_status_lbl.config(text=text, fg=color)
        if not active and not self.continuous:
            self.hud.listen_mode = False
        elif active:
            self.hud.listen_mode = True

    # ═══════════════════════════════════════════════════════════════════════
    #  CHAT HELPERS
    # ═══════════════════════════════════════════════════════════════════════
    def _add_message(self, speaker, text, tag):
        def _do():
            self.chat.configure(state="normal")
            ts = datetime.datetime.now().strftime("%H:%M:%S")
            prefix = f"\n┌─ [{ts}] {speaker}\n│  "
            self.chat.insert("end", prefix, tag)
            for i, line in enumerate(text.split("\n")):
                if i > 0:
                    self.chat.insert("end", "\n│  ", tag)
                self.chat.insert("end", line, tag)
            self.chat.insert("end", "\n└" + "─"*52 + "\n", "system")
            self.chat.configure(state="disabled")
            self.chat.see("end")
        self.root.after(0, _do)

    def _clear_chat(self):
        self.chat.configure(state="normal")
        self.chat.delete("1.0", "end")
        self.chat.configure(state="disabled")
        self._post_greeting()

    def _set_thinking(self, active):
        if active:
            self._animate_thinking()
        else:
            self.root.after(0, lambda: self.think_lbl.config(text=""))
            self.root.after(0, lambda: self.send_btn.config(bg=ACCENT2, text="SEND ▶"))

    def _animate_thinking(self, f=0):
        if not self.thinking: return
        d = ["◐","◓","◑","◒"][f%4]
        self.root.after(0, lambda: self.think_lbl.config(text=f"{d} Processing..."))
        self.root.after(0, lambda: self.send_btn.config(bg=BG_MID, text="WAIT..."))
        self.root.after(200, lambda: self._animate_thinking(f+1))

    def _post_greeting(self):
        g = random.choice(self.GREETINGS)
        self._add_message("J.A.R.V.I.S", g, "jarvis")
        if self.voice_on:
            self.voice_eng.speak(g)
        if not self.gemini.ready:
            self._add_message("J.A.R.V.I.S",
                f"Gemini AI offline. {self.gemini.last_error or 'Click API KEY to connect intelligence core.'} "
                "App control, notes, math, and voice are fully operational.", "error")
            if not self.api_key and not self._startup_api_prompted:
                self._startup_api_prompted = True
                self.root.after(600, self._set_api_key)
        if not SPEECH_AVAILABLE:
            self._add_message("J.A.R.V.I.S",
                "Voice input unavailable. Install SpeechRecognition and pyaudio.", "error")

    def _quick_cmd(self, cmd):
        self.input_var.set(cmd)
        self._send()

    def _quick_note(self):
        content = simpledialog.askstring("New Note", "Enter your note:", parent=self.root)
        if content and content.strip():
            note = self.notes_mgr.add(content.strip())
            self._add_message("J.A.R.V.I.S", f"Note {note['id']} saved.", "success")
            self._refresh_notes_list()

    def _quick_delete_note(self):
        sel = self.notes_list.curselection()
        if not sel:
            messagebox.showinfo("No Selection", "Select a note to delete."); return
        notes = self.notes_mgr.list_notes()
        if sel[0] < len(notes):
            nid = notes[sel[0]]["id"]
            self.notes_mgr.delete(nid)
            self._add_message("J.A.R.V.I.S", f"Note {nid} deleted.", "jarvis")
            self._refresh_notes_list()

    def _refresh_notes_list(self):
        self.notes_list.delete(0, "end")
        for n in self.notes_mgr.list_notes():
            short = n["content"][:28] + ("…" if len(n["content"])>28 else "")
            self.notes_list.insert("end", f"[{n['id']}] {short}")

    def _set_api_key(self):
        key = simpledialog.askstring("Gemini API Key",
            "Enter your Google AI Studio API key:\n(aistudio.google.com → Get API key)",
            parent=self.root, show="*")
        if key and key.strip():
            key = key.strip()
            self.gemini = GeminiClient(key)
            if self.gemini.ready:
                self.api_key = key
                set_saved_api_key(key)
                self.ai_lbl.config(text="● AI ONLINE", fg=ACCENT3)
                self.status_vars["AI CORE"].config(text="● ONLINE", fg=ACCENT3)
                msg = "Gemini AI connected and operational, sir."
                self._add_message("J.A.R.V.I.S", msg, "success")
                if self.voice_on: self.voice_eng.speak(msg)
            else:
                self._add_message("J.A.R.V.I.S",
                    f"Failed to connect. {self.gemini.last_error or 'Check your API key.'}", "error")

    # ── status / clock loop ────────────────────────────────────────────────
    def _start_status_loop(self):
        self._update_clock()

    def _update_clock(self):
        self.clock_lbl.config(text=datetime.datetime.now().strftime("🕐 %H:%M:%S"))
        if self.gemini.ready:
            self.ai_lbl.config(text="● AI ONLINE", fg=ACCENT3)
            self.status_vars["AI CORE"].config(text="● ONLINE", fg=ACCENT3)
        else:
            self.ai_lbl.config(text="● AI OFFLINE", fg=WARN)
            self.status_vars["AI CORE"].config(text="● OFFLINE", fg=WARN)
        self.root.after(1000, self._update_clock)

    def _on_close(self):
        self.voice_eng.stop()
        self.listener.stop_continuous()
        self.root.destroy()

    def run(self):
        self.root.mainloop()

# ═══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = JARVISApp()
    app.run()