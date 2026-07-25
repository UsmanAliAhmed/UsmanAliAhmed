import os
import sys
import time
import threading
import requests
import speech_recognition as sr
from colorama import Fore, Style, init

import system_control_phone
import voice_processor

# Initialize colorama
init(autoreset=True)

# Application state
TUNNEL_URL = ""
IS_LISTENING = False

def print_header():
    os.system('clear' if os.name != 'nt' else 'cls')
    print(f"{Fore.YELLOW}========================================={Style.RESET_ALL}")
    print(f"{Fore.YELLOW}           MZT MIGI PHONE HUB            {Style.RESET_ALL}")
    print(f"{Fore.YELLOW}   (Termux / Pydroid 3 Compatible)       {Style.RESET_ALL}")
    print(f"{Fore.YELLOW}========================================={Style.RESET_ALL}\n")

def check_pc_online():
    """Pings the PC Server to check if it's reachable."""
    if not TUNNEL_URL:
        return False
    try:
        url = f"{TUNNEL_URL}/api/ping"
        res = requests.get(url, timeout=3)
        if res.status_code == 200:
            return True
    except Exception:
        pass
    return False

def send_command_to_pc(command_text):
    """Sends voice/text command to the PC Flask server."""
    if not TUNNEL_URL:
        return None, "No Tunnel URL configured."
    try:
        url = f"{TUNNEL_URL}/api/command"
        res = requests.post(url, json={"command": command_text}, timeout=10)
        if res.status_code == 200:
            return res.json(), None
    except Exception as e:
        return None, str(e)
    return None, "Error communicating with PC."

def execute_phone_action(cmd_dict):
    """Executes a control action locally on the Phone (Termux/Pydroid)."""
    action = cmd_dict.get("action")
    if action == "mute_phone":
        return "Phone muted/unmuted." # Visual feedback
    elif action == "volume_up_phone":
        return system_control_phone.set_phone_volume(80)
    elif action == "volume_down_phone":
        return system_control_phone.set_phone_volume(20)
    elif action == "set_phone_volume":
        return system_control_phone.set_phone_volume(cmd_dict.get("level", 50))
    elif action == "launch_app_phone":
        return system_control_phone.open_app_phone(cmd_dict.get("app_name", ""))
    elif action == "open_url_phone":
        return system_control_phone.open_url_phone(cmd_dict.get("url", ""))
    elif action == "sync_clipboard_to_phone":
        if TUNNEL_URL:
            try:
                res = requests.get(f"{TUNNEL_URL}/api/clipboard", timeout=5)
                if res.status_code == 200:
                    text = res.json().get("clipboard", "")
                    system_control_phone.set_phone_clipboard(text)
                    return f"Synced PC clipboard to phone: '{text}'"
            except Exception as e:
                return f"Clipboard sync error: {e}"
        return "PC offline or Tunnel URL missing."
    elif action == "sync_clipboard_to_pc":
        current_text = system_control_phone.get_phone_clipboard()
        if TUNNEL_URL and current_text:
            try:
                res = requests.post(f"{TUNNEL_URL}/api/clipboard", json={"text": current_text}, timeout=5)
                if res.status_code == 200:
                    return "Synced Phone clipboard to PC."
            except Exception as e:
                return f"Clipboard sync error: {e}"
        return "PC offline or local clipboard empty."
    return f"Action '{action}' is not supported locally on the Phone."

def handle_processed_input(transcript):
    """Handles parsing and action execution."""
    print(f"\n{Fore.CYAN}[Processed Input]:{Style.RESET_ALL} {transcript}")

    # 1. Parse using Voice Processor
    cmd_dict, fb = voice_processor.parse_system_command(transcript, origin="phone")

    if cmd_dict:
        # Command matched a specific action
        target = cmd_dict.get("target")
        print(f"{Fore.YELLOW}[Command Type]:{Style.RESET_ALL} Local/Remote System command.")

        if target == "phone":
            # Action targeted to phone
            res = execute_phone_action(cmd_dict)
            print(f"{Fore.GREEN}[Phone Hub]:{Style.RESET_ALL} {res}")
            system_control_phone.speak_phone_tts(res)
        elif target == "pc":
            # Action targeted to PC -> check if PC is online
            if check_pc_online():
                print(f"{Fore.GREEN}[Phone Hub]:{Style.RESET_ALL} Sending command to PC...")
                data, err = send_command_to_pc(transcript)
                if err:
                    print(f"{Fore.RED}[Error sending to PC]:{Style.RESET_ALL} {err}")
                else:
                    feedback = data.get("feedback", "")
                    result = data.get("result", "")
                    print(f"{Fore.GREEN}[PC response]:{Style.RESET_ALL} {feedback}\n{result}")
                    system_control_phone.speak_phone_tts(feedback)
            else:
                # PC is offline -> fallback warning
                warning = "Command is for PC, but your PC is currently offline or unreachable. Command ignored."
                print(f"{Fore.RED}[Phone Hub]:{Style.RESET_ALL} {warning}")
                system_control_phone.speak_phone_tts(warning)
    else:
        # Conversation or request -> ask Gemini (local if key configured, or via PC if PC is online)
        print(f"{Fore.YELLOW}[Command Type]:{Style.RESET_ALL} Conversational/Request.")

        if voice_processor.GEMINI_API_KEY:
            # We have local Gemini API key
            print(f"{Fore.GREEN}[Phone Hub]:{Style.RESET_ALL} Querying local Gemini...")
            response = voice_processor.query_gemini(transcript)
            print(f"\n{Fore.YELLOW}MIGI:{Style.RESET_ALL} {response}\n")
            system_control_phone.speak_phone_tts(response)
        elif check_pc_online():
            # No local key, but PC is online -> delegate Gemini to PC
            print(f"{Fore.GREEN}[Phone Hub]:{Style.RESET_ALL} Forwarding conversational query to PC's Gemini...")
            data, err = send_command_to_pc(transcript)
            if err:
                print(f"{Fore.RED}[Error forwarding]:{Style.RESET_ALL} {err}")
            else:
                response = data.get("response", "Could not fetch AI response.")
                print(f"\n{Fore.YELLOW}MIGI (via PC):{Style.RESET_ALL} {response}\n")
                system_control_phone.speak_phone_tts(response)
        else:
            # PC offline & no local key
            response = f"I heard you say: '{transcript}'. PC is offline and no local Gemini key is set. Please check configuration."
            print(f"\n{Fore.YELLOW}MIGI:{Style.RESET_ALL} {response}\n")
            system_control_phone.speak_phone_tts(response)

def voice_listening_thread():
    global IS_LISTENING
    r = sr.Recognizer()

    # Simple microphone check / configuration
    try:
        with sr.Microphone() as source:
            r.adjust_for_ambient_noise(source, duration=1)
    except Exception as e:
        print(f"{Fore.RED}[Microphone Error]:{Style.RESET_ALL} {e}")
        IS_LISTENING = False
        return

    print(f"{Fore.GREEN}[Listening Module]:{Style.RESET_ALL} Continuous listening active. Speak clearly.")

    while IS_LISTENING:
        try:
            with sr.Microphone() as source:
                audio = r.listen(source, phrase_time_limit=5)
            transcript = r.recognize_google(audio)

            # Match wake word
            lower = transcript.lower()
            if any(ww in lower for ww in ["migi", "mee ghee", "ai"]):
                handle_processed_input(transcript)
        except sr.UnknownValueError:
            pass
        except Exception as e:
            time.sleep(1)

def main():
    global TUNNEL_URL, IS_LISTENING

    # Prompt for the Ngrok/Tunnel URL of the PC
    print_header()
    TUNNEL_URL = input(f"{Fore.YELLOW}Enter PC Tunnel URL (e.g., https://xyz.ngrok-free.app) or leave empty for offline phone control only:{Style.RESET_ALL} ").strip()

    # Optional Gemini Key
    gemini_key = input(f"{Fore.YELLOW}Enter local Gemini API key (optional - otherwise uses PC's Gemini or local fallback):{Style.RESET_ALL} ").strip()
    if gemini_key:
        voice_processor.configure_gemini(gemini_key)

    while True:
        print_header()
        pc_status = f"{Fore.GREEN}ONLINE" if check_pc_online() else f"{Fore.RED}OFFLINE / UNREACHABLE"
        print(f"PC connection status: {pc_status}{Style.RESET_ALL}")
        print(f"Current local key: {'Configured' if voice_processor.GEMINI_API_KEY else 'None'}\n")

        print("1. [Voice] Tap-to-Talk (One-shot voice command)")
        print("2. [Voice] Start continuous background wake-word listening")
        print("3. [Voice] Stop continuous listening")
        print("4. [Text] Type a command directly")
        print("5. [Settings] Change PC Tunnel URL")
        print("6. Exit")

        choice = input(f"\n{Fore.YELLOW}Select option (1-6):{Style.RESET_ALL} ").strip()

        if choice == "1":
            r = sr.Recognizer()
            try:
                with sr.Microphone() as source:
                    print(f"\n{Fore.CYAN}Listening... Speak now.{Style.RESET_ALL}")
                    r.adjust_for_ambient_noise(source, duration=0.5)
                    audio = r.listen(source, timeout=5, phrase_time_limit=5)
                print(f"{Fore.CYAN}Processing speech...{Style.RESET_ALL}")
                transcript = r.recognize_google(audio)
                handle_processed_input(transcript)
            except Exception as e:
                print(f"{Fore.RED}Failed to capture voice: {e}{Style.RESET_ALL}")
            input("\nPress Enter to return...")

        elif choice == "2":
            if not IS_LISTENING:
                IS_LISTENING = True
                threading.Thread(target=voice_listening_thread, daemon=True).start()
                print(f"\n{Fore.GREEN}Continuous wake-word listening started!{Style.RESET_ALL}")
            else:
                print(f"\n{Fore.YELLOW}Listening is already running in background.{Style.RESET_ALL}")
            time.sleep(1.5)

        elif choice == "3":
            if IS_LISTENING:
                IS_LISTENING = False
                print(f"\n{Fore.YELLOW}Continuous listening stopped.{Style.RESET_ALL}")
            else:
                print(f"\n{Fore.YELLOW}Continuous listening is not currently running.{Style.RESET_ALL}")
            time.sleep(1.5)

        elif choice == "4":
            cmd = input(f"\n{Fore.CYAN}Type your command:{Style.RESET_ALL} ").strip()
            if cmd:
                handle_processed_input(cmd)
            input("\nPress Enter to return...")

        elif choice == "5":
            TUNNEL_URL = input(f"\n{Fore.GOLD}Enter new PC Tunnel URL:{Style.RESET_ALL} ").strip()
            print(f"{Fore.GREEN}Tunnel URL updated.{Style.RESET_ALL}")
            time.sleep(1)

        elif choice == "6":
            IS_LISTENING = False
            print(f"\nGoodbye!")
            break

if __name__ == "__main__":
    main()
