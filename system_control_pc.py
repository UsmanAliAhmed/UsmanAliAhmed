import os
import sys
import subprocess
import pyperclip
import webbrowser
import platform
from colorama import Fore, Style

def speak_feedback(text):
    """Placeholder or stdout feedback if TTS is not configured on PC."""
    print(f"{Fore.GOLD}[MIGI PC]{Style.RESET_ALL} {text}")

def shutdown_pc():
    speak_feedback("Shutting down the PC...")
    if platform.system() == "Windows":
        os.system("shutdown /s /t 1")
    elif platform.system() == "Linux":
        os.system("shutdown -h now")
    elif platform.system() == "Darwin":
        os.system("osascript -e 'tell app \"System Events\" to shut down'")
    return "PC Shutdown initiated."

def restart_pc():
    speak_feedback("Restarting the PC...")
    if platform.system() == "Windows":
        os.system("shutdown /r /t 1")
    elif platform.system() == "Linux":
        os.system("shutdown -r now")
    elif platform.system() == "Darwin":
        os.system("osascript -e 'tell app \"System Events\" to restart'")
    return "PC Restart initiated."

def lock_pc():
    speak_feedback("Locking the PC...")
    if platform.system() == "Windows":
        import ctypes
        ctypes.windll.user32.LockWorkStation()
    elif platform.system() == "Darwin":
        os.system("pmset displaysleepnow")
    elif platform.system() == "Linux":
        # Attempt to lock standard Linux DE screensaver/display-manager
        os.system("xdg-screensaver lock || gnome-screensaver-command -l || dbus-send --type=method_call --dest=org.gnome.ScreenSaver /org/gnome/ScreenSaver org.gnome.ScreenSaver.Lock")
    return "PC lock initiated."

def set_pc_volume(level):
    """Sets volume level 0 to 100."""
    speak_feedback(f"Setting volume to {level}%")
    if platform.system() == "Windows":
        # Windows volume control using PowerShell core audio API
        try:
            ps_cmd = f"$wsh = New-Object -ComObject Wscript.Shell; 1..50 | % {{ $wsh.SendKeys([char]174) }}; $vol = [int]({level}/2); 1..$vol | % {{ $wsh.SendKeys([char]175) }}"
            subprocess.run(["powershell", "-Command", ps_cmd], shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass
    elif platform.system() == "Linux":
        subprocess.run(["amixer", "-D", "pulse", "sset", "Master", f"{level}%"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{level}%"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif platform.system() == "Darwin":
        volume_level = float(level) / 100.0 * 7.0 # macos volume is 0-7
        os.system(f"osascript -e 'set volume {volume_level}'")
    return f"Volume set to {level}%."

def mute_pc():
    speak_feedback("Muting/Unmuting PC...")
    if platform.system() == "Windows":
        try:
            import pyautogui
            pyautogui.press("volumemute")
        except Exception:
            pass
    elif platform.system() == "Linux":
        subprocess.run(["amixer", "-D", "pulse", "sset", "Master", "toggle"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif platform.system() == "Darwin":
        os.system("osascript -e 'set volume with output muted'")
    return "PC Volume muted/unmuted."

def volume_up_pc():
    speak_feedback("Increasing volume...")
    if platform.system() == "Windows":
        try:
            import pyautogui
            for _ in range(5):
                pyautogui.press("volumeup")
        except Exception:
            pass
    elif platform.system() == "Linux":
        subprocess.run(["amixer", "-D", "pulse", "sset", "Master", "5%+"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif platform.system() == "Darwin":
        os.system("osascript -e 'set volume (output volume of (get volume settings) + 5)'")
    return "PC Volume increased."

def volume_down_pc():
    speak_feedback("Decreasing volume...")
    if platform.system() == "Windows":
        try:
            import pyautogui
            for _ in range(5):
                pyautogui.press("volumedown")
        except Exception:
            pass
    elif platform.system() == "Linux":
        subprocess.run(["amixer", "-D", "pulse", "sset", "Master", "5%-"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif platform.system() == "Darwin":
        os.system("osascript -e 'set volume (output volume of (get volume settings) - 5)'")
    return "PC Volume decreased."

def type_text_pc(text):
    speak_feedback(f"Typing: {text}")
    try:
        import pyautogui
        pyautogui.write(text, interval=0.01)
    except Exception as e:
        return f"Error typing text: {e}"
    return "Text typed successfully."

def press_key_pc(key):
    speak_feedback(f"Pressing key: {key}")
    try:
        import pyautogui
        pyautogui.press(key)
    except Exception as e:
        return f"Error pressing key: {e}"
    return f"Key {key} pressed."

def open_settings_pc():
    speak_feedback("Opening Settings...")
    if platform.system() == "Windows":
        os.system("start ms-settings:")
    elif platform.system() == "Darwin":
        os.system("open -a 'System Settings'")
    elif platform.system() == "Linux":
        os.system("gnome-control-center & || unity-control-center &")
    return "Settings opened."

def launch_app_pc(app_name):
    speak_feedback(f"Launching app: {app_name}")
    app_lower = app_name.lower().strip()

    # Common app launch mapping
    if "chrome" in app_lower:
        if platform.system() == "Windows":
            os.system("start chrome")
        elif platform.system() == "Darwin":
            os.system("open -a 'Google Chrome'")
        else:
            os.system("google-chrome &")
    elif "notepad" in app_lower or "editor" in app_lower:
        if platform.system() == "Windows":
            os.system("start notepad")
        elif platform.system() == "Darwin":
            os.system("open -a TextEdit")
        else:
            os.system("gedit &")
    elif "calculator" in app_lower or "calc" in app_lower:
        if platform.system() == "Windows":
            os.system("start calc")
        elif platform.system() == "Darwin":
            os.system("open -a Calculator")
        else:
            os.system("gnome-calculator &")
    elif "browser" in app_lower:
        webbrowser.open("https://www.google.com")
    else:
        # Fallback to search in PATH or execute directly
        try:
            if platform.system() == "Windows":
                os.system(f"start {app_name}")
            else:
                os.system(f"{app_name} &")
        except Exception as e:
            return f"Failed to launch app {app_name}: {e}"
    return f"App '{app_name}' launched."

def search_files_pc(query, search_dir=None):
    """Searches for files/folders matching query in a specified directory (or home dir)."""
    speak_feedback(f"Searching for {query} on PC...")
    if not search_dir:
        search_dir = os.path.expanduser("~")

    matches = []
    # Limit search to avoid hanging system
    max_matches = 10
    query_lower = query.lower()

    for root, dirs, files in os.walk(search_dir):
        # Check directories
        for d in dirs:
            if query_lower in d.lower():
                matches.append(os.path.join(root, d))
                if len(matches) >= max_matches:
                    break
        if len(matches) >= max_matches:
            break
        # Check files
        for f in files:
            if query_lower in f.lower():
                matches.append(os.path.join(root, f))
                if len(matches) >= max_matches:
                    break
        if len(matches) >= max_matches:
            break

    if matches:
        # Format nice output list
        response = f"Found {len(matches)} matches on PC:\n" + "\n".join(matches)
        return response
    return f"No matches found for '{query}' on PC."

def open_path_pc(path_str):
    """Opens a file, folder, or URL."""
    speak_feedback(f"Opening path: {path_str}")
    try:
        if path_str.startswith("http://") or path_str.startswith("https://"):
            webbrowser.open(path_str)
            return f"URL opened in browser: {path_str}"

        path_str = os.path.expanduser(path_str)
        if not os.path.exists(path_str):
            return f"Path does not exist: {path_str}"

        if platform.system() == "Windows":
            os.startfile(path_str)
        elif platform.system() == "Darwin":
            subprocess.run(["open", path_str])
        else:
            subprocess.run(["xdg-open", path_str])
        return f"Successfully opened {path_str}."
    except Exception as e:
        return f"Error opening path {path_str}: {e}"

def get_clipboard_pc():
    return pyperclip.paste()

def set_clipboard_pc(text):
    pyperclip.copy(text)
    return "PC clipboard updated successfully."
