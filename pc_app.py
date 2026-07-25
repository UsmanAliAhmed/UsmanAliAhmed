import os
import sys
import threading
import time
import requests
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from PIL import Image, ImageTk
from flask import Flask, request, jsonify
from pyngrok import ngrok
import speech_recognition as sr
from gtts import gTTS
import subprocess

import system_control_pc
import voice_processor

# Initialize Flask
app = Flask(__name__)

# Server configuration state
PC_PORT = 5001
SHARED_CLIPBOARD = ""
GEMINI_KEY = ""
TUNNEL_URL = ""

@app.route("/api/ping", methods=["GET"])
def ping():
    return jsonify({"status": "online", "message": "MIGI PC is active."})

@app.route("/api/clipboard", methods=["GET", "POST"])
def api_clipboard():
    global SHARED_CLIPBOARD
    if request.method == "POST":
        data = request.json or {}
        text = data.get("text", "")
        SHARED_CLIPBOARD = text
        system_control_pc.set_clipboard_pc(text)
        return jsonify({"status": "success", "message": "PC Clipboard updated."})
    else:
        current_cb = system_control_pc.get_clipboard_pc()
        return jsonify({"status": "success", "clipboard": current_cb})

@app.route("/api/command", methods=["POST"])
def api_command():
    data = request.json or {}
    command_text = data.get("command", "")

    # Process local action or remote action
    cmd_dict, fb = voice_processor.parse_system_command(command_text, origin="pc")
    if cmd_dict:
        # Action is targeted to PC
        action = cmd_dict.get("action")
        target = cmd_dict.get("target")

        if target == "pc":
            result = execute_pc_action(cmd_dict)
            return jsonify({"status": "success", "feedback": fb, "result": result})
        else:
            return jsonify({"status": "forwarded", "feedback": fb, "cmd_dict": cmd_dict})
    else:
        # General question -> run through Gemini
        gemini_response = voice_processor.query_gemini(command_text)
        return jsonify({"status": "gemini", "response": gemini_response})

@app.route("/api/open_url", methods=["POST"])
def api_open_url():
    data = request.json or {}
    url = data.get("url", "")
    res = system_control_pc.open_path_pc(url)
    return jsonify({"status": "success", "message": res})

def execute_pc_action(cmd_dict):
    action = cmd_dict.get("action")
    if action == "shutdown_pc":
        return system_control_pc.shutdown_pc()
    elif action == "restart_pc":
        return system_control_pc.restart_pc()
    elif action == "lock_pc":
        return system_control_pc.lock_pc()
    elif action == "mute_pc":
        return system_control_pc.mute_pc()
    elif action == "volume_up_pc":
        return system_control_pc.volume_up_pc()
    elif action == "volume_down_pc":
        return system_control_pc.volume_down_pc()
    elif action == "set_pc_volume":
        return system_control_pc.set_pc_volume(cmd_dict.get("level", 50))
    elif action == "open_settings_pc":
        return system_control_pc.open_settings_pc()
    elif action == "launch_app_pc":
        return system_control_pc.launch_app_pc(cmd_dict.get("app_name", ""))
    elif action == "search_files_pc":
        return system_control_pc.search_files_pc(cmd_dict.get("query", ""))
    elif action == "open_path_pc":
        return system_control_pc.open_path_pc(cmd_dict.get("path", ""))
    elif action == "type_text_pc":
        return system_control_pc.type_text_pc(cmd_dict.get("text", ""))
    elif action == "sync_clipboard_to_pc":
        # Handled inside CLI or client response, but let's sync local too
        return "Clipboard sync on PC requested."
    return f"Action '{action}' not recognized."


# Background Flask runner
def start_flask():
    app.run(host="0.0.0.0", port=PC_PORT, debug=False, use_reloader=False)

# Tkinter UI Application
class MigiPcApp:
    def __init__(self, root):
        self.root = root
        self.root.title("MZT MIGI - PC CONTROL HUB")
        self.root.geometry("600x750")
        self.root.configure(bg="#121212") # Luxury Charcoal Black

        self.is_listening = False
        self.ngrok_auth_token = ""
        self.ngrok_tunnel = None

        # Configure Styles
        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.style.configure("TLabel", background="#121212", foreground="#D4AF37") # Gold text
        self.style.configure("TButton", background="#1C1C1C", foreground="#D4AF37", bordercolor="#D4AF37")

        self.build_ui()
        self.start_background_server()

    def build_ui(self):
        # Header / Brand Section
        self.header_frame = tk.Frame(self.root, bg="#121212")
        self.header_frame.pack(fill=tk.X, pady=10)

        # Logo handling
        logo_path = "logo.jpg"
        if os.path.exists(logo_path):
            try:
                img = Image.open(logo_path)
                img = img.resize((150, 150), Image.Resampling.LANCZOS)
                self.logo_img = ImageTk.PhotoImage(img)
                self.logo_lbl = tk.Label(self.header_frame, image=self.logo_img, bg="#121212")
                self.logo_lbl.pack()
            except Exception as e:
                print(f"Error loading logo: {e}")

        self.title_lbl = tk.Label(self.header_frame, text="MZT MIGI ASSISTANT", font=("Helvetica", 18, "bold"), fg="#D4AF37", bg="#121212")
        self.title_lbl.pack(pady=5)

        # Status & Controls Frame
        self.ctrl_frame = tk.Frame(self.root, bg="#1C1C1C", bd=2, relief=tk.RIDGE)
        self.ctrl_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        # Status Label
        self.status_lbl = tk.Label(self.ctrl_frame, text="System: Online (Local Port: 5001)", font=("Helvetica", 11), fg="#D4AF37", bg="#1C1C1C")
        self.status_lbl.pack(pady=10)

        # Tunnel Section
        self.tunnel_frame = tk.Frame(self.ctrl_frame, bg="#1C1C1C")
        self.tunnel_frame.pack(fill=tk.X, padx=15, pady=5)

        tk.Label(self.tunnel_frame, text="Ngrok Auth Token:", fg="#D4AF37", bg="#1C1C1C").pack(side=tk.LEFT)
        self.ngrok_entry = tk.Entry(self.tunnel_frame, bg="#2C2C2C", fg="#FFFFFF", insertbackground="#D4AF37", bd=1)
        self.ngrok_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        self.tunnel_btn = tk.Button(self.tunnel_frame, text="Start Tunnel", bg="#D4AF37", fg="#121212", font=("Helvetica", 9, "bold"), command=self.toggle_tunnel)
        self.tunnel_btn.pack(side=tk.RIGHT)

        # Tunnel URL Display
        self.tunnel_url_lbl = tk.Label(self.ctrl_frame, text="Tunnel URL: None (Local Mode Only)", font=("Helvetica", 10, "italic"), fg="#888888", bg="#1C1C1C")
        self.tunnel_url_lbl.pack(pady=5)

        # API Key Section
        self.api_frame = tk.Frame(self.ctrl_frame, bg="#1C1C1C")
        self.api_frame.pack(fill=tk.X, padx=15, pady=5)

        tk.Label(self.api_frame, text="Gemini API Key:", fg="#D4AF37", bg="#1C1C1C").pack(side=tk.LEFT)
        self.api_entry = tk.Entry(self.api_frame, show="*", bg="#2C2C2C", fg="#FFFFFF", insertbackground="#D4AF37", bd=1)
        self.api_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        self.save_api_btn = tk.Button(self.api_frame, text="Save Key", bg="#121212", fg="#D4AF37", command=self.save_api_key)
        self.save_api_btn.pack(side=tk.RIGHT)

        # Voice Trigger Section
        self.voice_frame = tk.Frame(self.ctrl_frame, bg="#1C1C1C")
        self.voice_frame.pack(fill=tk.X, pady=15)

        self.listen_btn = tk.Button(self.voice_frame, text="START MIGI VOICE", bg="#D4AF37", fg="#121212", font=("Helvetica", 12, "bold"), height=2, command=self.toggle_voice_listening)
        self.listen_btn.pack(fill=tk.X, padx=30)

        # Output Console log
        tk.Label(self.ctrl_frame, text="Console Log:", fg="#D4AF37", bg="#1C1C1C", font=("Helvetica", 10, "bold")).pack(anchor=tk.W, padx=15, pady=5)
        self.log_txt = tk.Text(self.ctrl_frame, bg="#121212", fg="#00FF00", font=("Consolas", 9), height=8)
        self.log_txt.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)

        self.log("MZT MIGI Assistant Hub initialised.")

    def log(self, text):
        self.log_txt.insert(tk.END, f"[{time.strftime('%H:%M:%S')}] {text}\n")
        self.log_txt.see(tk.END)

    def start_background_server(self):
        self.server_thread = threading.Thread(target=start_flask, daemon=True)
        self.server_thread.start()
        self.log("Flask API running on background port 5001.")

    def toggle_tunnel(self):
        global TUNNEL_URL
        if self.ngrok_tunnel:
            # Stop tunnel
            ngrok.disconnect(self.ngrok_tunnel.public_url)
            self.ngrok_tunnel = None
            TUNNEL_URL = ""
            self.tunnel_url_lbl.config(text="Tunnel URL: None (Local Mode Only)", fg="#888888")
            self.tunnel_btn.config(text="Start Tunnel")
            self.log("Ngrok tunnel closed.")
        else:
            token = self.ngrok_entry.get().strip()
            if not token:
                messagebox.showerror("Error", "Please provide a valid Ngrok Auth Token.")
                return
            try:
                ngrok.set_auth_token(token)
                self.ngrok_tunnel = ngrok.connect(PC_PORT)
                TUNNEL_URL = self.ngrok_tunnel.public_url
                self.tunnel_url_lbl.config(text=f"Tunnel URL: {TUNNEL_URL}", fg="#00FF00")
                self.tunnel_btn.config(text="Stop Tunnel")
                self.log(f"Ngrok tunnel active: {TUNNEL_URL}")
                # Copy public URL to clipboard for easy phone access
                system_control_pc.set_clipboard_pc(TUNNEL_URL)
                self.log("Tunnel URL copied to PC clipboard. Paste it in your Phone's MIGI configuration.")
            except Exception as e:
                messagebox.showerror("Tunnel Error", str(e))
                self.log(f"Failed to start tunnel: {e}")

    def save_api_key(self):
        key = self.api_entry.get().strip()
        if key:
            voice_processor.configure_gemini(key)
            self.log("Gemini API Key saved and configured.")
            messagebox.showinfo("Success", "Gemini API Key successfully configured!")
        else:
            messagebox.showwarning("Warning", "API Key is empty.")

    def toggle_voice_listening(self):
        if self.is_listening:
            self.is_listening = False
            self.listen_btn.config(text="START MIGI VOICE", bg="#D4AF37", fg="#121212")
            self.log("Continuous voice listening stopped.")
        else:
            self.is_listening = True
            self.listen_btn.config(text="MIGI IS LISTENING...", bg="#FF0000", fg="#FFFFFF")
            self.log("Continuous voice listening started. Say 'MIGI' or 'Ai' before commands.")
            threading.Thread(target=self.voice_listening_loop, daemon=True).start()

    def voice_listening_loop(self):
        r = sr.Recognizer()
        # Adjust for ambient noise once
        with sr.Microphone() as source:
            r.adjust_for_ambient_noise(source, duration=1)

        while self.is_listening:
            try:
                with sr.Microphone() as source:
                    self.log("Listening...")
                    audio = r.listen(source, phrase_time_limit=5)

                self.log("Processing speech...")
                transcript = r.recognize_google(audio)
                self.log(f"You said: {transcript}")

                # Check for MIGI wake words
                lower = transcript.lower()
                if any(ww in lower for ww in ["migi", "mee ghee", "ai"]):
                    # Parse local command first
                    cmd_dict, fb = voice_processor.parse_system_command(transcript, origin="pc")
                    if cmd_dict:
                        self.log(f"Matched Command: {fb}")
                        if cmd_dict.get("target") == "pc":
                            res = execute_pc_action(cmd_dict)
                            self.log(res)
                    else:
                        # Fallback to Gemini
                        response = voice_processor.query_gemini(transcript)
                        self.log(f"MIGI: {response}")
                        # Text-to-Speech feedback
                        self.speak_response(response)
            except sr.UnknownValueError:
                pass
            except Exception as e:
                self.log(f"Voice loop error: {e}")
                time.sleep(1)

    def speak_response(self, text):
        try:
            tts = gTTS(text=text, lang='en')
            tts.save("response.mp3")
            if sys.platform == "win32":
                os.system("start response.mp3")
            elif sys.platform == "darwin":
                os.system("afplay response.mp3")
            else:
                os.system("play response.mp3 || mpv --no-video response.mp3")
        except Exception as e:
            self.log(f"TTS Error: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app_instance = MigiPcApp(root)
    root.mainloop()
