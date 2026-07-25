import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import sys
import os
import time

# Attempt import of SpeechRecognition, otherwise offer fallback/instructions
try:
    import speech_recognition as sr
except ImportError:
    sr = None

# Attempt import of Pillow to show luxury brand logo
try:
    from PIL import Image, ImageTk
except ImportError:
    Image, ImageTk = None, None

from adb_controller import ADBController
from voice_processor import VoiceProcessor

class AndroidVoiceApp:
    def __init__(self, root):
        self.root = root
        self.root.title("MZT Luxury Infinix Hot 40i Voice Controller")
        self.root.geometry("680x820")
        self.root.resizable(False, False)

        # Premium Luxury Theme Colors based on user logo
        self.colors = {
            "bg": "#0a0a0c",       # True Deep Black
            "card": "#141418",     # Premium Dark Grey / Obsidian
            "accent": "#d4af37",   # Royal Gold
            "text": "#f3e5ab",     # Soft Creamy Gold Text
            "muted": "#8a7e58",     # Muted Vintage Gold / Bronze
            "success": "#50fa7b",   # Green
            "warning": "#f1fa8c",   # Yellow
            "danger": "#ff5555"     # Red
        }

        self.root.configure(bg=self.colors["bg"])

        # Configure custom Tkinter styles
        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.style.configure(".", background=self.colors["bg"], foreground=self.colors["text"])
        self.style.configure("TLabel", background=self.colors["bg"], foreground=self.colors["text"])
        self.style.configure("TFrame", background=self.colors["bg"])
        self.style.configure("Card.TFrame", background=self.colors["card"])
        self.style.configure("Primary.TButton", background=self.colors["accent"], foreground=self.colors["bg"], borderwidth=0, font=("Helvetica", 10, "bold"))
        self.style.configure("Secondary.TButton", background=self.colors["card"], foreground=self.colors["text"], borderwidth=0, font=("Helvetica", 10))

        # State variables
        self.adb = ADBController()
        self.processor = VoiceProcessor(self.adb)
        self.is_listening = False
        self.recognizer = sr.Recognizer() if sr else None
        self.microphone = None

        self.setup_ui()
        self.check_system_dependencies()
        self.start_connection_monitoring()

    def check_system_dependencies(self):
        """Checks if speech recognition or other packages are missing and warns nicely"""
        missing = []
        if not sr:
            missing.append("SpeechRecognition")
        try:
            import pyaudio
        except ImportError:
            missing.append("PyAudio")

        if missing:
            warning_msg = f"Notice: Missing system libraries: {', '.join(missing)}.\n\n" \
                          "The voice recognition button may fail. To resolve this, run:\n" \
                          "pip install -r requirements.txt\n\n" \
                          "In the meantime, you can use the Manual Command Input box to test commands!"
            self.log(warning_msg, "warning")

    def setup_ui(self):
        # Header / Logo Frame
        header_frame = ttk.Frame(self.root)
        header_frame.pack(fill=tk.X, padx=20, pady=10)

        # Display brand logo if possible
        logo_loaded = False
        if Image and ImageTk:
            try:
                logo_path = "logo.jpg"
                if os.path.exists(logo_path):
                    img = Image.open(logo_path)
                    img = img.resize((120, 120), Image.Resampling.LANCZOS)
                    self.logo_img = ImageTk.PhotoImage(img)

                    self.logo_label = tk.Label(header_frame, image=self.logo_img, bg=self.colors["bg"])
                    self.logo_label.pack(side=tk.LEFT, padx=(0, 15))
                    logo_loaded = True
            except Exception as e:
                print(f"Error loading logo image: {e}")

        # Text details next to logo or centered
        text_frame = ttk.Frame(header_frame)
        text_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        title_label = tk.Label(text_frame, text="MZT VOICE CONTROLLER", font=("Helvetica", 18, "bold"), bg=self.colors["bg"], fg=self.colors["accent"])
        title_label.pack(anchor=tk.W, pady=(15, 0) if logo_loaded else 5)

        subtitle_label = tk.Label(text_frame, text="Royal Infinix Hot 40i Assistant • Hands-Free Edition", font=("Helvetica", 10, "italic"), bg=self.colors["bg"], fg=self.colors["muted"])
        subtitle_label.pack(anchor=tk.W)

        # ----------------- CONNECTION FRAME -----------------
        conn_card = ttk.Frame(self.root, style="Card.TFrame")
        conn_card.pack(fill=tk.X, padx=20, pady=10)

        conn_pad = ttk.Frame(conn_card, style="Card.TFrame")
        conn_pad.pack(padx=15, pady=12, fill=tk.X)

        conn_title = tk.Label(conn_pad, text="Wireless Debugging Settings", font=("Helvetica", 11, "bold"), bg=self.colors["card"], fg=self.colors["accent"])
        conn_title.grid(row=0, column=0, columnspan=4, sticky=tk.W, pady=(0, 10))

        # IP Label & Entry
        ip_lbl = tk.Label(conn_pad, text="IP Address:", bg=self.colors["card"], fg=self.colors["text"])
        ip_lbl.grid(row=1, column=0, sticky=tk.W, pady=5)
        self.ip_var = tk.StringVar(value="192.168.10.6") # Pre-configured for user's Infinix Hot 40i
        self.ip_entry = tk.Entry(conn_pad, textvariable=self.ip_var, width=15, bg=self.colors["bg"], fg=self.colors["text"], insertbackground=self.colors["text"], relief=tk.FLAT)
        self.ip_entry.grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)

        # Port Label & Entry
        port_lbl = tk.Label(conn_pad, text="Port:", bg=self.colors["card"], fg=self.colors["text"])
        port_lbl.grid(row=1, column=2, sticky=tk.W, pady=5, padx=(10, 0))
        self.port_var = tk.StringVar(value="42793") # Pre-configured for user's Infinix Hot 40i
        self.port_entry = tk.Entry(conn_pad, textvariable=self.port_var, width=8, bg=self.colors["bg"], fg=self.colors["text"], insertbackground=self.colors["text"], relief=tk.FLAT)
        self.port_entry.grid(row=1, column=3, sticky=tk.W, padx=5, pady=5)

        # Buttons
        self.btn_connect = tk.Button(conn_pad, text="Connect Phone", command=self.connect_phone, bg=self.colors["accent"], fg=self.colors["bg"], font=("Helvetica", 9, "bold"), relief=tk.FLAT, activebackground=self.colors["accent"])
        self.btn_connect.grid(row=2, column=0, columnspan=2, pady=(10, 0), sticky=tk.W+tk.E)

        # Device Status Indicator
        self.lbl_status = tk.Label(conn_pad, text="Status: Disconnected 🔴", font=("Helvetica", 10, "bold"), bg=self.colors["card"], fg=self.colors["danger"])
        self.lbl_status.grid(row=2, column=2, columnspan=2, pady=(10, 0), sticky=tk.E, padx=5)

        # ----------------- PAIRING SETUP PANEL (Android 11+) -----------------
        pair_card = ttk.Frame(self.root, style="Card.TFrame")
        pair_card.pack(fill=tk.X, padx=20, pady=5)

        pair_pad = ttk.Frame(pair_card, style="Card.TFrame")
        pair_pad.pack(padx=15, pady=8, fill=tk.X)

        pair_title = tk.Label(pair_pad, text="Android 11+ Pairing Setup (First Time Only)", font=("Helvetica", 10, "bold"), bg=self.colors["card"], fg=self.colors["muted"])
        pair_title.grid(row=0, column=0, columnspan=4, sticky=tk.W, pady=(0, 5))

        # Pairing Port
        pair_port_lbl = tk.Label(pair_pad, text="Pairing Port:", bg=self.colors["card"], fg=self.colors["text"], font=("Helvetica", 9))
        pair_port_lbl.grid(row=1, column=0, sticky=tk.W, pady=2)
        self.pair_port_var = tk.StringVar()
        self.pair_port_entry = tk.Entry(pair_pad, textvariable=self.pair_port_var, width=8, bg=self.colors["bg"], fg=self.colors["text"], insertbackground=self.colors["text"], relief=tk.FLAT)
        self.pair_port_entry.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)

        # Pairing Code
        pair_code_lbl = tk.Label(pair_pad, text="Pairing Code:", bg=self.colors["card"], fg=self.colors["text"], font=("Helvetica", 9))
        pair_code_lbl.grid(row=1, column=2, sticky=tk.W, pady=2, padx=(10, 0))
        self.pair_code_var = tk.StringVar()
        self.pair_code_entry = tk.Entry(pair_pad, textvariable=self.pair_code_var, width=10, bg=self.colors["bg"], fg=self.colors["text"], insertbackground=self.colors["text"], relief=tk.FLAT)
        self.pair_code_entry.grid(row=1, column=3, sticky=tk.W, padx=5, pady=2)

        # Pair Button
        self.btn_pair = tk.Button(pair_pad, text="Pair Device", command=self.pair_phone, bg=self.colors["muted"], fg=self.colors["bg"], font=("Helvetica", 8, "bold"), relief=tk.FLAT, activebackground=self.colors["accent"])
        self.btn_pair.grid(row=2, column=0, columnspan=4, pady=(5, 0), sticky=tk.W+tk.E)

        # ----------------- VOICE CONTROL PANEL -----------------
        voice_card = ttk.Frame(self.root, style="Card.TFrame")
        voice_card.pack(fill=tk.X, padx=20, pady=5)

        voice_pad = ttk.Frame(voice_card, style="Card.TFrame")
        voice_pad.pack(padx=15, pady=15, fill=tk.X)

        voice_title = tk.Label(voice_pad, text="Voice Control Center", font=("Helvetica", 12, "bold"), bg=self.colors["card"], fg=self.colors["accent"])
        voice_title.pack(anchor=tk.W, pady=(0, 10))

        # Big Microphone Button
        self.mic_btn = tk.Button(voice_pad, text="🎤 Start Listening", font=("Helvetica", 12, "bold"), bg="#1a1a24", fg=self.colors["text"], height=2, relief=tk.FLAT, activebackground=self.colors["accent"], activeforeground=self.colors["bg"], command=self.toggle_microphone_listening)
        self.mic_btn.pack(fill=tk.X, pady=5)

        # Manual Command Input
        manual_frame = ttk.Frame(voice_pad, style="Card.TFrame")
        manual_frame.pack(fill=tk.X, pady=(10, 0))

        manual_lbl = tk.Label(manual_frame, text="Type command:", bg=self.colors["card"], fg=self.colors["text"])
        manual_lbl.pack(side=tk.LEFT)

        self.manual_var = tk.StringVar()
        self.manual_entry = tk.Entry(manual_frame, textvariable=self.manual_var, bg=self.colors["bg"], fg=self.colors["text"], insertbackground=self.colors["text"], relief=tk.FLAT)
        self.manual_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        self.manual_entry.bind("<Return>", lambda e: self.send_manual_command())

        send_btn = tk.Button(manual_frame, text="Send", command=self.send_manual_command, bg=self.colors["accent"], fg=self.colors["bg"], font=("Helvetica", 8, "bold"), relief=tk.FLAT)
        send_btn.pack(side=tk.RIGHT)

        # ----------------- LOGS & TERMINAL -----------------
        logs_title = tk.Label(self.root, text="Activity & Output Logs", font=("Helvetica", 11, "bold"), bg=self.colors["bg"], fg=self.colors["text"])
        logs_title.pack(anchor=tk.W, padx=20, pady=(10, 2))

        log_frame = ttk.Frame(self.root)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

        self.log_area = scrolledtext.ScrolledText(log_frame, bg=self.colors["card"], fg=self.colors["text"], wrap=tk.WORD, font=("Consolas", 10), relief=tk.FLAT, insertbackground=self.colors["text"])
        self.log_area.pack(fill=tk.BOTH, expand=True)

        # Help Guide / Commands Cheatsheet label
        cheatsheet_lbl = tk.Label(self.root, text="💡 Tip: Say commands like: 'open YouTube', 'scroll down', 'click Search', 'type hello', 'go back'", font=("Helvetica", 8, "italic"), bg=self.colors["bg"], fg=self.colors["muted"])
        cheatsheet_lbl.pack(pady=(0, 15))

    def log(self, message, tag="info"):
        """Thread-safe logging helper"""
        prefix = f"[{time.strftime('%H:%M:%S')}] "
        self.log_area.configure(state=tk.NORMAL)

        # Color markup tagging
        color_map = {
            "info": self.colors["text"],
            "success": self.colors["success"],
            "warning": self.colors["warning"],
            "error": self.colors["danger"]
        }

        self.log_area.insert(tk.END, prefix + message + "\n")
        self.log_area.see(tk.END)
        self.log_area.configure(state=tk.DISABLED)

    def start_connection_monitoring(self):
        """Starts a background thread to update phone status indicator periodically"""
        def monitor_loop():
            while True:
                time.sleep(4)
                if self.adb.device_connected:
                    connected = self.adb.check_connection()
                    self.update_status_indicator(connected)

        t = threading.Thread(target=monitor_loop, daemon=True)
        t.start()

    def update_status_indicator(self, connected):
        if connected:
            self.lbl_status.config(text="Status: Connected 🟢", fg=self.colors["success"])
        else:
            self.lbl_status.config(text="Status: Disconnected 🔴", fg=self.colors["danger"])

    def pair_phone(self):
        """Trigger Android 11+ pairing sequence in background thread"""
        ip = self.ip_var.get().strip()
        port = self.pair_port_var.get().strip()
        code = self.pair_code_var.get().strip()

        if not ip or not port or not code:
            messagebox.showerror("Error", "Please fill in IP Address, Pairing Port, and 6-digit Pairing Code.")
            return

        self.log(f"Pairing with {ip}:{port} using code {code}...", "info")

        def run_pair():
            success, msg = self.adb.pair_device(ip, port, code)
            if success:
                self.log(msg, "success")
                messagebox.showinfo("Success", "Device paired successfully! Now you can click 'Connect Phone' above.")
            else:
                self.log(msg, "error")
                messagebox.showerror("Pairing Failed", msg)

        threading.Thread(target=run_pair, daemon=True).start()

    def connect_phone(self):
        """Trigger connection sequentially in a thread to keep GUI responsive"""
        ip = self.ip_var.get().strip()
        port = self.port_var.get().strip()

        if not ip or not port:
            messagebox.showerror("Error", "Please specify both IP Address and Port.")
            return

        self.log(f"Connecting to {ip}:{port}...", "info")

        def run_connect():
            success, msg = self.adb.connect_device(ip, port)
            if success:
                self.log(msg, "success")
                self.update_status_indicator(True)
            else:
                self.log(msg, "error")
                self.update_status_indicator(False)

        threading.Thread(target=run_connect, daemon=True).start()

    def send_manual_command(self):
        cmd = self.manual_var.get().strip()
        if not cmd:
            return
        self.manual_var.set("")
        self.log(f"Manual Input: {cmd}", "info")
        self.execute_command_flow(cmd)

    def toggle_microphone_listening(self):
        if not sr:
            messagebox.showerror("Error", "SpeechRecognition is not installed. Use 'Manual Input' instead, or install package requirements.")
            return

        if self.is_listening:
            self.is_listening = False
            self.mic_btn.config(text="🎤 Start Listening", bg="#1a1a24")
            self.log("Voice listening stopped.", "info")
        else:
            self.is_listening = True
            self.mic_btn.config(text="🛑 Listening... (Say Command)", bg=self.colors["danger"])
            self.log("Voice listening active. Go ahead and speak...", "success")

            # Start mic stream in a daemon background thread
            threading.Thread(target=self.voice_listening_worker, daemon=True).start()

    def voice_listening_worker(self):
        """Continuous mic listening thread"""
        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.8)
                while self.is_listening:
                    try:
                        self.log("Listening for voice input...", "info")
                        audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=5)

                        if not self.is_listening:
                            break

                        self.log("Analyzing speech...", "info")
                        text = self.recognizer.recognize_google(audio)
                        self.log(f"Heard: '{text}'", "success")

                        # Process command immediately
                        self.execute_command_flow(text)

                    except sr.WaitTimeoutError:
                        continue # loop back to listen
                    except sr.UnknownValueError:
                        self.log("Could not understand audio. Try speaking clearly.", "warning")
                    except sr.RequestError as e:
                        self.log(f"Google speech error: {e}", "error")
                        break
                    except Exception as e:
                        self.log(f"Mic error: {e}", "error")
                        break
        except Exception as ex:
            self.log(f"Could not open microphone: {ex}. Please check your default mic is enabled.", "error")
            self.is_listening = False
            self.root.after(0, lambda: self.mic_btn.config(text="🎤 Start Listening", bg="#1a1a24"))

    def execute_command_flow(self, phrase):
        """Runs command match and triggers execution in background thread"""
        def worker():
            success, message = self.processor.process_command(phrase)
            if success:
                self.log(f"✔ Success: {message}", "success")
            else:
                self.log(f"❌ Failed: {message}", "error")

        threading.Thread(target=worker, daemon=True).start()

def main():
    root = tk.Tk()
    app = AndroidVoiceApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
