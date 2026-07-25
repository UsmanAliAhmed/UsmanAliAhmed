import os
import subprocess
import shutil
import platform
import sys

def run_termux_cmd(args):
    """Safely executes a termux-api command if available."""
    try:
        # Check if termux-api commands are available
        if shutil.which(args[0]):
            res = subprocess.run(args, capture_output=True, text=True, check=True)
            return res.stdout.strip(), None
        else:
            return None, f"Termux command '{args[0]}' is not available on this platform/device."
    except Exception as e:
        return None, str(e)

def is_android():
    """Simple check to see if we're on Android or if running in Termux."""
    return "ANDROID_DATA" in os.environ or platform.system().lower() == "linux" and shutil.which("termux-info")

def set_phone_volume(level):
    """Sets phone media volume using Termux API or generic fallback."""
    # Convert level to 0-15 scale common in Android
    android_volume = int(float(level) / 100.0 * 15.0)

    # 1. Try termux-api
    out, err = run_termux_cmd(["termux-volume", "music", str(android_volume)])
    if out is not None:
        return f"Phone volume set to {level}% via Termux-API."

    # 2. Try generic android system command (requires shell / root / adb context locally)
    try:
        subprocess.run(["media", "volume", "--stream", "3", "--set", str(android_volume)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return f"Phone volume set to {level}%."
    except Exception:
        pass

    return f"Set volume request received for Phone: {level}%."

def get_phone_clipboard():
    """Gets local clipboard on Phone."""
    # 1. Try termux-api
    out, err = run_termux_cmd(["termux-clipboard-get"])
    if out is not None:
        return out

    # 2. Try generic pyperclip (works in Pydroid 3 if setup or on PC fallback)
    try:
        import pyperclip
        return pyperclip.paste()
    except Exception:
        pass

    return ""

def set_phone_clipboard(text):
    """Sets local clipboard on Phone."""
    # 1. Try termux-api
    out, err = run_termux_cmd(["termux-clipboard-set", text])
    if out is not None:
        return "Phone clipboard updated via Termux-API."

    # 2. Try generic pyperclip
    try:
        import pyperclip
        pyperclip.copy(text)
        return "Phone clipboard updated."
    except Exception as e:
        return f"Failed to update Phone clipboard: {e}"

def speak_phone_tts(text):
    """Speaks feedback out loud using Termux-API TTS or fallback."""
    # 1. Try termux-api TTS
    out, err = run_termux_cmd(["termux-tts-speak", text])
    if out is not None:
        return "Text spoken via Termux TTS."

    # 2. Fallback to gTTS & local player
    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang="en")
        tts.save("phone_feedback.mp3")
        if shutil.which("play"):
            subprocess.run(["play", "phone_feedback.mp3"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif shutil.which("mpv"):
            subprocess.run(["mpv", "--no-video", "phone_feedback.mp3"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif shutil.which("termux-media-player"):
            subprocess.run(["termux-media-player", "play", "phone_feedback.mp3"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "Text spoken via gTTS."
    except Exception as e:
        print(f"[Phone Speak Error]: {e}")

    print(f"[Phone TTS]: {text}")
    return "Feedback displayed on screen."

def open_url_phone(url):
    """Opens a website url on the phone."""
    # 1. Try termux-open
    out, err = run_termux_cmd(["termux-open", url])
    if out is not None:
        return f"Opened URL on Phone: {url}"

    # 2. Try standard webbrowser
    try:
        import webbrowser
        webbrowser.open(url)
        return f"Opened URL: {url}"
    except Exception as e:
        return f"Failed to open URL on phone: {e}"

def share_text_phone(text):
    """Shares text globally on the phone using Termux API share."""
    out, err = run_termux_cmd(["termux-share", "-a", "send", "-t", "text/plain", text])
    if out is not None:
        return "Text shared successfully on Phone."
    return "Sharing is only supported with Termux-API installed."

def open_app_phone(package_or_app_name):
    """Opens an app on the phone."""
    # Pydroid/Termux launch options:
    # 1. Using am (Activity Manager) start
    # Common packages
    packages = {
        "chrome": "com.android.chrome",
        "youtube": "com.google.android.youtube",
        "whatsapp": "com.whatsapp",
        "settings": "com.android.settings",
        "camera": "com.android.camera",
        "gallery": "com.google.android.apps.photos",
        "maps": "com.google.android.apps.maps",
        "play store": "com.android.vending"
    }

    target = packages.get(package_or_app_name.lower().strip(), package_or_app_name.strip())

    try:
        # Launching via monkey command
        subprocess.run(["am", "force-stop", target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        res = subprocess.run(["monkey", "-p", target, "-c", "android.intent.category.LAUNCHER", "1"], capture_output=True, text=True)
        if "Events injected" in res.stdout:
            return f"Launched phone app: {package_or_app_name}"
    except Exception:
        pass

    # 2. Try termux-open intent
    out, err = run_termux_cmd(["termux-open", f"intent:#Intent;package={target};end"])
    if out is not None:
        return f"Launched phone app via Termux intent: {package_or_app_name}"

    return f"Requested to open app: {package_or_app_name} on phone."
