import unittest
from unittest.mock import patch, MagicMock
import voice_processor
import system_control_pc
import system_control_phone

class TestMigiSystem(unittest.TestCase):
    def test_clean_transcript(self):
        self.assertEqual(voice_processor.clean_transcript("Migi open chrome"), "open chrome")
        self.assertEqual(voice_processor.clean_transcript("Ai search files"), "search files")
        self.assertEqual(voice_processor.clean_transcript("mee ghee volume up"), "volume up")

    def test_parse_system_command_pc_actions(self):
        cmd, fb = voice_processor.parse_system_command("Migi shutdown pc", origin="pc")
        self.assertIsNotNone(cmd)
        self.assertEqual(cmd["action"], "shutdown_pc")
        self.assertEqual(cmd["target"], "pc")

        cmd, fb = voice_processor.parse_system_command("Ai set pc volume to 75", origin="pc")
        self.assertIsNotNone(cmd)
        self.assertEqual(cmd["action"], "set_pc_volume")
        self.assertEqual(cmd["level"], 75)

    def test_parse_system_command_phone_actions(self):
        cmd, fb = voice_processor.parse_system_command("Migi open settings on phone", origin="phone")
        self.assertIsNotNone(cmd)
        self.assertEqual(cmd["action"], "launch_app_phone")
        self.assertEqual(cmd["app_name"], "settings")

        cmd, fb = voice_processor.parse_system_command("Ai send clipboard to phone", origin="phone")
        self.assertIsNotNone(cmd)
        self.assertEqual(cmd["action"], "sync_clipboard_to_phone")

    def test_local_gemini_fallback(self):
        voice_processor.GEMINI_API_KEY = ""
        res = voice_processor.query_gemini("Migi tell me a joke")
        self.assertIn("Configure your Gemini API key", res)

if __name__ == "__main__":
    unittest.main()
