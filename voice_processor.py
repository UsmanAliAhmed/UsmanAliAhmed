import os
import re
import google.generativeai as genai

# Setup Gemini Config
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

def configure_gemini(api_key):
    global GEMINI_API_KEY
    if api_key:
        GEMINI_API_KEY = api_key
        genai.configure(api_key=api_key)
        return True
    return False

# Attempt to configure if key is present in env
if GEMINI_API_KEY:
    configure_gemini(GEMINI_API_KEY)

def clean_transcript(text):
    """Clean the spoken voice input from wake words or extraneous characters."""
    if not text:
        return ""
    # Look for MIGI, Mee Ghee, or Ai wake words
    text_clean = re.sub(r'^(migi|mee\s*ghee|ai|hey\s*migi|hey\s*ai|ok\s*migi)\b', '', text, flags=re.IGNORECASE).strip()
    # Remove leading commas or punctuation
    text_clean = re.sub(r'^[,\.\s\?\!]+', '', text_clean).strip()
    return text_clean

def parse_system_command(text, origin="pc"):
    """
    Parses natural speech commands into concrete executable commands for PC or Phone.
    Returns: (command_dict, feedback_message) or (None, None) if not a system command.
    origin: 'pc' if command was spoken/initiated on PC, 'phone' if on phone.
    """
    text_clean = clean_transcript(text)
    text_lower = text_clean.lower()

    if not text_lower:
        return None, None

    # --- Clipboard Synchronization Commands ---
    if "send clipboard to pc" in text_lower or "sync clipboard to pc" in text_lower:
        return {"action": "sync_clipboard_to_pc", "target": "pc"}, "Syncing clipboard to PC..."

    if "send clipboard to phone" in text_lower or "sync clipboard to phone" in text_lower:
        return {"action": "sync_clipboard_to_phone", "target": "phone"}, "Syncing clipboard to phone..."

    # --- File/URL Sharing Continuity ---
    match_send_url_pc = re.search(r'(?:open|send)\s+(https?://\S+|www\.\S+)\s+(?:on|to)\s+pc', text_lower)
    if match_send_url_pc:
        url = match_send_url_pc.group(1)
        return {"action": "open_url_pc", "target": "pc", "url": url}, f"Opening URL on PC: {url}"

    match_send_url_phone = re.search(r'(?:open|send)\s+(https?://\S+|www\.\S+)\s+(?:on|to)\s+phone', text_lower)
    if match_send_url_phone:
        url = match_send_url_phone.group(1)
        return {"action": "open_url_phone", "target": "phone", "url": url}, f"Opening URL on Phone: {url}"

    # General Open URL (if spoken as "open http...")
    match_url = re.search(r'(?:open|go to)\s+(https?://\S+|www\.\S+)', text_lower)
    if match_url:
        url = match_url.group(1)
        # Default target is current origin
        return {"action": f"open_url_{origin}", "target": origin, "url": url}, f"Opening URL: {url}"

    # --- Type Text Commands ---
    match_type = re.search(r'(?:type|keyboard|write)\s+(.+)', text_lower)
    if match_type:
        text_to_type = match_type.group(1)
        # Usually targeted to PC
        return {"action": "type_text_pc", "target": "pc", "text": text_to_type}, f"Typing on PC: {text_to_type}"

    # --- PC Controls ---
    if "shutdown pc" in text_lower or "shut down pc" in text_lower or "pc shutdown" in text_lower:
        return {"action": "shutdown_pc", "target": "pc"}, "Shutting down the PC..."

    if "restart pc" in text_lower or "pc restart" in text_lower:
        return {"action": "restart_pc", "target": "pc"}, "Restarting the PC..."

    if "lock pc" in text_lower or "pc lock" in text_lower:
        return {"action": "lock_pc", "target": "pc"}, "Locking the PC..."

    if "mute pc" in text_lower or "pc mute" in text_lower:
        return {"action": "mute_pc", "target": "pc"}, "Toggling PC mute..."

    if "volume up pc" in text_lower or "pc volume up" in text_lower or ("volume up" in text_lower and origin == "pc"):
        return {"action": "volume_up_pc", "target": "pc"}, "Increasing PC volume..."

    if "volume down pc" in text_lower or "pc volume down" in text_lower or ("volume down" in text_lower and origin == "pc"):
        return {"action": "volume_down_pc", "target": "pc"}, "Decreasing PC volume..."

    match_pc_vol = re.search(r'(?:set\s+)?pc\s+volume\s+(?:to\s+)?(\d+)', text_lower)
    if match_pc_vol:
        vol = int(match_pc_vol.group(1))
        return {"action": "set_pc_volume", "target": "pc", "level": vol}, f"Setting PC volume to {vol}%"

    if "open settings on phone" in text_lower or "phone settings" in text_lower:
        return {"action": "launch_app_phone", "target": "phone", "app_name": "settings"}, "Opening phone settings..."

    if "open settings" in text_lower or "pc settings" in text_lower:
        return {"action": "open_settings_pc", "target": "pc"}, "Opening PC settings..."

    # --- PC File Search & Path Opening ---
    match_search_pc = re.search(r'(?:search|find)\s+(.+?)\s+on\s+pc', text_lower)
    if match_search_pc:
        query = match_search_pc.group(1)
        return {"action": "search_files_pc", "target": "pc", "query": query}, f"Searching PC for {query}..."

    match_open_path = re.search(r'(?:open\s+file|open\s+folder|open\s+path|open)\s+([\/\\a-zA-Z0-9_\-\.\s:]+)', text_lower)
    if match_open_path:
        path_candidate = match_open_path.group(1).strip()
        # Filter common non-path words to avoid false positive matches
        non_path_words = ["settings", "chrome", "notepad", "calculator", "browser", "app", "pc", "phone", "volume", "clipboard"]
        if not any(word == path_candidate for word in non_path_words):
            return {"action": "open_path_pc", "target": "pc", "path": path_candidate}, f"Opening PC path: {path_candidate}"

    # --- PC Launch Apps ---
    match_launch_pc = re.search(r'(?:launch|open)\s+(.+?)\s+on\s+pc', text_lower)
    if match_launch_pc:
        app_name = match_launch_pc.group(1)
        return {"action": "launch_app_pc", "target": "pc", "app_name": app_name}, f"Launching {app_name} on PC..."

    # Generic Open/Launch
    match_launch_generic = re.search(r'(?:launch|open)\s+(.+)', text_lower)
    if match_launch_generic:
        app_name = match_launch_generic.group(1)
        # If spoken from PC, launch on PC. If spoken from Phone, launch on phone.
        return {"action": f"launch_app_{origin}", "target": origin, "app_name": app_name}, f"Launching {app_name} on {origin}..."

    # --- Phone Controls ---
    if "mute phone" in text_lower or "phone mute" in text_lower:
        return {"action": "mute_phone", "target": "phone"}, "Muting phone..."

    if "volume up phone" in text_lower or "phone volume up" in text_lower or ("volume up" in text_lower and origin == "phone"):
        return {"action": "volume_up_phone", "target": "phone"}, "Increasing phone volume..."

    if "volume down phone" in text_lower or "phone volume down" in text_lower or ("volume down" in text_lower and origin == "phone"):
        return {"action": "volume_down_phone", "target": "phone"}, "Decreasing phone volume..."

    match_phone_vol = re.search(r'(?:set\s+)?phone\s+volume\s+(?:to\s+)?(\d+)', text_lower)
    if match_phone_vol:
        vol = int(match_phone_vol.group(1))
        return {"action": "set_phone_volume", "target": "phone", "level": vol}, f"Setting Phone volume to {vol}%"

    match_launch_phone = re.search(r'(?:launch|open)\s+(.+?)\s+on\s+phone', text_lower)
    if match_launch_phone:
        app_name = match_launch_phone.group(1)
        return {"action": "launch_app_phone", "target": "phone", "app_name": app_name}, f"Launching {app_name} on Phone..."

    return None, None

def query_gemini(prompt):
    """Sends the user's prompt to Gemini API if configured; otherwise returns standard friendly response."""
    cleaned = clean_transcript(prompt)
    if not cleaned:
        return "How can I help you today?"

    if not GEMINI_API_KEY:
        # Standard intelligent rule-based response if API key is not configured
        return f"I heard you say: '{cleaned}'. (Configure your Gemini API key in settings to unlock complete AI reasoning!)"

    try:
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(cleaned)
        return response.text.strip()
    except Exception as e:
        return f"Error contacting Gemini: {e}. (Falling back to local Mode: I heard '{cleaned}')"
