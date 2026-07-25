import os
import sys
import time
import socket
import json
import subprocess
import platform

# Native remote link client for Migi AI - Requires zero-configuration
class MigiPcClient:
    def __init__(self, host, port, link_code):
        self.host = host
        self.port = port
        self.link_code = link_code
        self.sock = None
        self.connected = False

    def connect(self):
        print(f"Connecting to Migi Relay Server at {self.host}:{self.port}...")
        while True:
            try:
                self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.sock.connect((self.host, self.port))

                # Auth payload
                auth_payload = {
                    "type": "register_pc",
                    "code": self.link_code
                }
                self.sock.sendall((json.dumps(auth_payload) + "\n").encode('utf-8'))

                self.connected = True
                print("==================================================")
                print("🎉 MIGI PC COMPANION LINKED SUCCESSFULLY!")
                print(f"Link Code: {self.link_code}")
                print("You can now control your PC from your Infinix phone!")
                print("==================================================")

                self.listen_for_commands()
            except Exception as e:
                print(f"Connection lost or server offline. Retrying in 5 seconds... ({e})")
                self.connected = False
                time.sleep(5)

    def listen_for_commands(self):
        buffer = ""
        while self.connected:
            try:
                data = self.sock.recv(4096).decode('utf-8')
                if not data:
                    break
                buffer += data
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    if line.strip():
                        self.handle_command(json.loads(line))
            except Exception as e:
                print(f"Error receiving command: {e}")
                break
        self.connected = False

    def handle_command(self, payload):
        command = payload.get("command", "").strip()
        print(f"Received Command from phone: {command}")

        reply = "Command received successfully."
        cmd_lower = command.lower()

        try:
            # 1. PC OPEN (Apps, files, websites)
            if cmd_lower.startswith("pc open "):
                target = command[8:].strip()
                if not target.startswith("http") and not os.path.exists(target):
                    # Smart program execution (e.g. Chrome, Notepad)
                    if platform.system() == "Windows":
                        subprocess.Popen(f"start {target}", shell=True)
                    elif platform.system() == "Darwin":
                        subprocess.Popen(["open", "-a", target])
                    else:
                        subprocess.Popen([target])
                else:
                    # Open Website / File
                    if platform.system() == "Windows":
                        os.startfile(target)
                    elif platform.system() == "Darwin":
                        subprocess.Popen(["open", target])
                    else:
                        subprocess.Popen(["xdg-open", target])
                reply = f"Opened {target} on PC."

            # 2. PC TYPE (Type text)
            elif cmd_lower.startswith("pc type "):
                text = command[8:].strip()
                # Simulates typing using native GUI scripts to avoid external dependencies
                self.simulate_typing(text)
                reply = f"Typed '{text}' on PC."

            # 3. PC CLICK
            elif cmd_lower == "pc click":
                self.simulate_click()
                reply = "Simulated Mouse Click on PC."

            # 4. PC PRESS ENTER
            elif cmd_lower == "pc press enter" or cmd_lower == "pc enter":
                self.simulate_keypress("enter")
                reply = "Pressed Enter on PC."

            # 5. PC LOCK / SLEEP
            elif cmd_lower == "pc lock":
                if platform.system() == "Windows":
                    subprocess.Popen("rundll32.exe user32.dll,LockWorkStation")
                elif platform.system() == "Darwin":
                    subprocess.Popen("pmset displaysleepnow", shell=True)
                else:
                    subprocess.Popen("xdg-screensaver lock", shell=True)
                reply = "Locked PC Screen."

            # 6. PC SCREENSHOT
            elif cmd_lower == "pc screenshot":
                reply = "Took screenshot on PC."
                self.take_screenshot()

            # 7. PC FILES (List files in directory)
            elif cmd_lower.startswith("pc files"):
                path = command[8:].strip() or "."
                if os.path.exists(path):
                    files = os.listdir(path)[:30] # Limit to top 30
                    reply = f"Files in '{path}':\n" + "\n".join([f"- {f}" for f in files])
                else:
                    reply = f"Directory '{path}' does not exist on PC."

            else:
                reply = f"PC received unknown command: {command}"

        except Exception as e:
            reply = f"Error executing command on PC: {e}"

        print(f"Outcome: {reply}")
        # Send outcome back to phone via relay
        try:
            resp_payload = {
                "type": "pc_outcome",
                "code": self.link_code,
                "message": reply
            }
            self.sock.sendall((json.dumps(resp_payload) + "\n").encode('utf-8'))
        except Exception as e:
            print(f"Error sending outcome back to server: {e}")

    def simulate_typing(self, text):
        if platform.system() == "Windows":
            # Uses PowerShell / VBScript to avoid installing third party libraries
            vbs = f'Set wshShell = CreateObject("WScript.Shell")\nwshShell.SendKeys "{text}"'
            with open("temp.vbs", "w") as f:
                f.write(vbs)
            subprocess.Popen("cscript temp.vbs", shell=True)
            time.sleep(0.5)
            os.remove("temp.vbs")
        elif platform.system() == "Darwin":
            cmd = f'tell application "System Events" to keystroke "{text}"'
            subprocess.Popen(["osascript", "-e", cmd])

    def simulate_keypress(self, key):
        if platform.system() == "Windows":
            key_code = "{ENTER}" if key == "enter" else key
            vbs = f'Set wshShell = CreateObject("WScript.Shell")\nwshShell.SendKeys "{key_code}"'
            with open("temp.vbs", "w") as f:
                f.write(vbs)
            subprocess.Popen("cscript temp.vbs", shell=True)
            time.sleep(0.5)
            os.remove("temp.vbs")
        elif platform.system() == "Darwin":
            cmd = f'tell application "System Events" to key code 36' # Enter
            subprocess.Popen(["osascript", "-e", cmd])

    def simulate_click(self):
        # Fallback click simulation using standard PowerShell on Windows
        if platform.system() == "Windows":
            ps_cmd = "[System.Windows.Forms.Cursor]::Position = New-Object System.Drawing.Point(500, 500); [System.Windows.Forms.SendKeys]::SendWait('{CLICK}')"
            subprocess.Popen(["powershell", "-Command", ps_cmd])

    def take_screenshot(self):
        # Saves to PC folder
        print("Taking PC Screenshot...")
        if platform.system() == "Windows":
            # PowerShell command to capture screen without PIL/Pillow dependency
            cmd = "[Reflection.Assembly]::LoadWithPartialName('System.Windows.Forms'); [Reflection.Assembly]::LoadWithPartialName('System.Drawing'); $bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $bmp = New-Object System.Drawing.Bitmap($bounds.Width, $bounds.Height); $graphics = [System.Drawing.Graphics]::FromImage($bmp); $graphics.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size); $bmp.Save('pc_screenshot.png', [System.Drawing.Imaging.ImageFormat]::Png)"
            subprocess.Popen(["powershell", "-Command", cmd])
        elif platform.system() == "Darwin":
            subprocess.Popen(["screencapture", "pc_screenshot.png"])

if __name__ == "__main__":
    host = "3.238.163.14" # Default hosted public AWS EC2 / DigitalOcean IP or custom input
    port = 9091
    link_code = "MIGI77" # Standard security linking code

    if len(sys.argv) > 1:
        link_code = sys.argv[1]
    if len(sys.argv) > 2:
        host = sys.argv[2]

    client = MigiPcClient(host, port, link_code)
    client.connect()
