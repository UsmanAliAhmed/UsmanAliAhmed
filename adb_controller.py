import subprocess
import re
import xml.etree.ElementTree as ET
import os
import time

class ADBController:
    def __init__(self, ip=None, port=None):
        self.ip = ip
        self.port = port
        self.device_connected = False
        self.adb_path = "adb"  # Assumes adb is in system PATH, user-friendly instructions will guide how to install

    def execute_adb_command(self, args):
        """Runs an ADB command and returns (stdout, stderr, success)"""
        cmd = [self.adb_path] + args
        try:
            # Use startupinfo to prevent console window flashing on Windows
            startupinfo = None
            if os.name == 'nt':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=10,
                startupinfo=startupinfo
            )
            return result.stdout, result.stderr, result.returncode == 0
        except FileNotFoundError:
            return "", "ADB executable not found. Please ensure ADB is installed and added to PATH.", False
        except subprocess.TimeoutExpired:
            return "", "ADB command timed out.", False
        except Exception as e:
            return "", str(e), False

    def pair_device(self, ip, port, code):
        """Pairs an Android 11+ device using 'adb pair' and a 6-digit pairing code"""
        target = f"{ip}:{port}"
        cmd = [self.adb_path, "pair", target]
        try:
            startupinfo = None
            if os.name == 'nt':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

            # Since adb pair asks for input, we pass the code via stdin
            result = subprocess.run(
                cmd,
                input=f"{code}\n",
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=15,
                startupinfo=startupinfo
            )

            if "successfully paired to" in result.stdout.lower():
                return True, f"Successfully paired with {target}!"
            else:
                return False, f"Pairing failed.\nOutput: {result.stdout or result.stderr}"
        except Exception as e:
            return False, f"Error during pairing: {str(e)}"

    def connect_device(self, ip, port):
        """Connects to the phone via Wireless Debugging (ADB connect) with automated self-healing server resets"""
        self.ip = ip
        self.port = port
        target = f"{ip}:{port}"

        # First, disconnect any existing sessions to ensure a clean slate
        self.execute_adb_command(["disconnect", target])

        # Attempt connection
        stdout, stderr, success = self.execute_adb_command(["connect", target])

        # Self-healing: If connection failed or is stuck 'offline', reset ADB server and retry
        if not success or "failed" in stdout.lower() or "unable" in stdout.lower() or not stdout.strip():
            # Reset local ADB server to clear stuck ports
            self.execute_adb_command(["kill-server"])
            time.sleep(1.0)
            self.execute_adb_command(["start-server"])
            time.sleep(1.5)

            # Retry connection
            stdout, stderr, success = self.execute_adb_command(["connect", target])

        if "connected to" in stdout.lower() or "already connected" in stdout.lower():
            # Double check with devices list to ensure it's fully authorized and online
            time.sleep(1.0)
            if self.check_connection():
                return True, f"Successfully connected to {target}!"
            else:
                return False, f"Connected to {target}, but device shows as 'unauthorized' or 'offline'.\n💡 Tip: If you have never connected before, click 'Pair Phone' first in the Pairing Setup panel below!"
        else:
            detail = (stdout or stderr or "No response from device").strip()
            return False, f"Failed to connect to {target}.\nDetail: {detail}\n\n💡 Troubleshooting Tips:\n1. Make sure both your Phone and PC are on the exact same Wi-Fi network.\n2. Verify that 'Wireless Debugging' is turned ON in developer options.\n3. Make sure the Port matches the number currently shown on your phone's screen."

    def check_connection(self):
        """Checks if the device is currently listed and authorized"""
        stdout, _, success = self.execute_adb_command(["devices"])
        if not success:
            self.device_connected = False
            return False

        lines = stdout.strip().split("\n")
        # Line 0 is 'List of devices attached'
        for line in lines[1:]:
            if self.ip and self.port:
                target = f"{self.ip}:{self.port}"
                if target in line and "device" in line and "offline" not in line and "unauthorized" not in line:
                    self.device_connected = True
                    return True
            else:
                # If no specific IP:PORT, check if any device is connected
                if "device" in line and "offline" not in line and "unauthorized" not in line:
                    self.device_connected = True
                    return True
        self.device_connected = False
        return False

    def tap(self, x, y):
        """Simulates a tap at (x, y) coordinates"""
        _, _, success = self.execute_adb_command(["shell", "input", "tap", str(x), str(y)])
        return success

    def swipe(self, x1, y1, x2, y2, duration_ms=300):
        """Simulates a swipe from (x1, y1) to (x2, y2) over dynamic duration"""
        _, _, success = self.execute_adb_command(["shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(duration_ms)])
        return success

    def type_text(self, text):
        """Types text into the currently focused input field, sanitizing spaces for ADB"""
        # ADB 'input text' needs spaces to be escaped as '%s' or wrapped
        # Let's replace actual spaces with %s and escape special characters
        sanitized = text.replace(" ", "%s")
        # Escape characters that are special in shell
        sanitized = re.sub(r'([&|<>#*?()$])', r'\\\1', sanitized)
        _, _, success = self.execute_adb_command(["shell", "input", "text", sanitized])
        return success

    def press_key(self, keycode):
        """Presses a hardware/virtual key (e.g., 3=Home, 4=Back, 26=Power, 82=Menu)"""
        # Keycodes: Back=4, Home=3, Power=26, App Switch/Recents=187, Enter=66
        key_map = {
            "home": "3",
            "back": "4",
            "power": "26",
            "recents": "187",
            "enter": "66",
            "volume_up": "24",
            "volume_down": "25",
            "mute": "164"
        }
        code = key_map.get(str(keycode).lower(), str(keycode))
        _, _, success = self.execute_adb_command(["shell", "input", "keyevent", code])
        return success

    def open_url(self, url):
        """Opens a web URL or an intent URL (like YouTube, Google Maps)"""
        if not url.startswith("http://") and not url.startswith("https://"):
            url = "https://" + url
        _, _, success = self.execute_adb_command(["shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", url])
        return success

    def open_app_by_search(self, app_name):
        """Attempts to open an app by looking through installed packages"""
        # Common packages shortcut list
        app_shortcuts = {
            "chrome": "com.android.chrome",
            "google": "com.google.android.googlequicksearchbox",
            "youtube": "com.google.android.youtube",
            "maps": "com.google.android.apps.maps",
            "whatsapp": "com.whatsapp",
            "facebook": "com.facebook.katana",
            "instagram": "com.instagram.android",
            "settings": "com.android.settings",
            "camera": "com.android.camera",
            "phone": "com.android.dialer",
            "contacts": "com.android.contacts",
            "messages": "com.google.android.apps.messaging",
            "play store": "com.android.vending",
            "gallery": "com.android.gallery3d",
            "clock": "com.android.deskclock",
            "calculator": "com.android.calculator2",
        }

        app_name_lower = app_name.lower().strip()

        # Check standard shortcut
        if app_name_lower in app_shortcuts:
            package = app_shortcuts[app_name_lower]
            _, _, success = self.execute_adb_command(["shell", "monkey", "-p", package, "-c", "android.intent.category.LAUNCHER", "1"])
            return success

        # Fallback: Query installed packages and search for the closest match
        stdout, _, success = self.execute_adb_command(["shell", "pm", "list", "packages"])
        if success:
            packages = [line.replace("package:", "").strip() for line in stdout.split("\n") if line.strip()]
            for pkg in packages:
                # E.g. com.android.settings contains 'settings'
                parts = pkg.split(".")
                if any(app_name_lower in part for part in parts):
                    # Launch using monkey
                    _, _, ok = self.execute_adb_command(["shell", "monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1"])
                    if ok:
                        return True
        return False

    def dump_and_parse_ui(self):
        """Dumps current screen UI via uiautomator and returns parsed elements list"""
        # Ensure we clean previous dump
        self.execute_adb_command(["shell", "rm", "/data/local/tmp/window_dump.xml"])

        # Trigger UI dump on phone
        stdout, stderr, success = self.execute_adb_command(["shell", "uiautomator", "dump", "/data/local/tmp/window_dump.xml"])
        if not success or "UI hierchary dumped to" not in stdout:
            # Try fallback dump path in case of permission issues
            stdout, stderr, success = self.execute_adb_command(["shell", "uiautomator", "dump", "/sdcard/window_dump.xml"])
            dump_path = "/sdcard/window_dump.xml"
        else:
            dump_path = "/data/local/tmp/window_dump.xml"

        if not success:
            return []

        # Read the dump content using cat (fastest, avoiding local file creation on PC)
        xml_content, _, ok = self.execute_adb_command(["shell", "cat", dump_path])
        if not ok or not xml_content.strip():
            return []

        # Clean XML in case ADB shell outputs extra text
        xml_content = xml_content.strip()
        if not xml_content.startswith("<?xml") and "<hierarchy" in xml_content:
            idx = xml_content.find("<hierarchy")
            if idx != -1:
                xml_content = xml_content[idx:]

        elements = []
        try:
            root = ET.fromstring(xml_content)
            for node in root.iter():
                attrib = node.attrib
                if not attrib:
                    continue

                text = attrib.get("text", "").strip()
                content_desc = attrib.get("content-desc", "").strip()
                bounds = attrib.get("bounds", "")
                resource_id = attrib.get("resource-id", "").strip()
                class_name = attrib.get("class", "").strip()
                clickable = attrib.get("clickable", "false").lower() == "true"

                if (text or content_desc) and bounds:
                    # Parse bounds e.g. "[0,0][1080,2400]"
                    match = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds)
                    if match:
                        x1, y1, x2, y2 = map(int, match.groups())
                        # Calculate center point
                        cx = (x1 + x2) // 2
                        cy = (y1 + y2) // 2
                        elements.append({
                            "text": text,
                            "content_desc": content_desc,
                            "resource_id": resource_id,
                            "class": class_name,
                            "clickable": clickable,
                            "cx": cx,
                            "cy": cy,
                            "bounds": (x1, y1, x2, y2)
                        })
        except Exception as e:
            # Log error internally and return whatever we have
            print(f"XML Parsing error: {e}")
            pass

        return elements

    def click_element_by_text(self, target_text):
        """Finds a UI element with matching text or description and clicks it"""
        elements = self.dump_and_parse_ui()
        target_lower = target_text.lower().strip()

        # First priority: exact match on text or content-desc
        for el in elements:
            if el["text"].lower() == target_lower or el["content_desc"].lower() == target_lower:
                return self.tap(el["cx"], el["cy"]), f"Clicked exact match '{target_text}' at ({el['cx']}, {el['cy']})"

        # Second priority: substring match
        for el in elements:
            if target_lower in el["text"].lower() or target_lower in el["content_desc"].lower():
                return self.tap(el["cx"], el["cy"]), f"Clicked substring match '{el['text'] or el['content_desc']}' at ({el['cx']}, {el['cy']})"

        # Third priority: check if target is a resource-id / class shortcut
        for el in elements:
            if target_lower in el["resource_id"].lower():
                return self.tap(el["cx"], el["cy"]), f"Clicked resource-id match '{el['resource_id']}'"

        return False, f"Could not find any visible element matching '{target_text}'"
