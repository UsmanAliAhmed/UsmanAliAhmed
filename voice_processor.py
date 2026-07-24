import re

class VoiceProcessor:
    def __init__(self, adb_controller):
        self.adb = adb_controller

        # Patterns for various speech commands
        self.commands = [
            # 1. Tap/Click command
            (r"^(?:click|tap|press|select|go to|open to)\s+(.+)$", self.handle_click),

            # 2. Open Application command
            (r"^(?:open|launch|start|run)\s+app\s+(.+)$", self.handle_open_app),
            (r"^(?:open|launch|start|run)\s+(?!app\s)(.+)$", self.handle_open_app), # e.g., "open Chrome"

            # 3. Swipe / Scroll commands
            (r"^(?:scroll|swipe)\s+down$", lambda m: (self.adb.swipe(540, 1600, 540, 400), "Scrolled down")),
            (r"^(?:scroll|swipe)\s+up$", lambda m: (self.adb.swipe(540, 400, 540, 1600), "Scrolled up")),
            (r"^(?:scroll|swipe)\s+left$", lambda m: (self.adb.swipe(900, 1000, 100, 1000), "Swiped left")),
            (r"^(?:scroll|swipe)\s+right$", lambda m: (self.adb.swipe(100, 1000, 900, 1000), "Swiped right")),

            # 4. Typing commands
            (r"^(?:type|write|input|enter text)\s+(.+)$", self.handle_type_text),

            # 5. System Keys / Navigation
            (r"^go\s+back$", lambda m: (self.adb.press_key("back"), "Pressed back button")),
            (r"^go\s+home$", lambda m: (self.adb.press_key("home"), "Pressed home button")),
            (r"^(?:show|open)\s+(?:recents|recent apps|apps list)$", lambda m: (self.adb.press_key("recents"), "Opened recent apps")),
            (r"^press\s+enter$", lambda m: (self.adb.press_key("enter"), "Pressed enter")),

            # 6. Volume Control
            (r"^volume\s+up$", lambda m: (self.adb.press_key("volume_up"), "Volume increased")),
            (r"^volume\s+down$", lambda m: (self.adb.press_key("volume_down"), "Volume decreased")),
            (r"^(?:mute|unmute)$", lambda m: (self.adb.press_key("mute"), "Toggled mute status")),

            # 7. Web/URL Openers
            (r"^(?:search\s+for|google|open\s+website)\s+(.+)$", self.handle_search_web),
        ]

    def handle_click(self, match):
        target = match.group(1).strip()
        # Check if it looks like coordinates, e.g., "click 500 600"
        coord_match = re.match(r"^(\d+)\s+(\d+)$", target)
        if coord_match:
            x, y = map(int, coord_match.groups())
            success = self.adb.tap(x, y)
            return success, f"Tapped coordinates ({x}, {y})"

        # Else, click via text-matching
        success, msg = self.adb.click_element_by_text(target)
        return success, msg

    def handle_open_app(self, match):
        app_name = match.group(1).strip()
        success = self.adb.open_app_by_search(app_name)
        if success:
            return True, f"Opened app '{app_name}'"
        return False, f"Could not find or open app '{app_name}'"

    def handle_type_text(self, match):
        text_to_type = match.group(1).strip()
        success = self.adb.type_text(text_to_type)
        if success:
            return True, f"Typed text: '{text_to_type}'"
        return False, "Failed to type text."

    def handle_search_web(self, match):
        query = match.group(1).strip()
        # If it's a domain name, open it directly, else search on Google
        if re.match(r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,6}(/.*)?$", query):
            success = self.adb.open_url(query)
            return success, f"Opened website: {query}"
        else:
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            success = self.adb.open_url(search_url)
            return success, f"Google searched for: '{query}'"

    def process_command(self, phrase: str):
        """Processes raw spoken phrase, matches with rules, executes, and returns (success, details)"""
        phrase_clean = phrase.lower().strip()

        # Strip leading conversational fillers
        phrase_clean = re.sub(r"^(?:hey assistant|assistant|phone|please|can you|could you)\s+", "", phrase_clean)

        for pattern, handler in self.commands:
            match = re.match(pattern, phrase_clean)
            if match:
                try:
                    return handler(match)
                except Exception as e:
                    return False, f"Error executing command: {str(e)}"

        return False, f"Command not recognized: '{phrase}'"
