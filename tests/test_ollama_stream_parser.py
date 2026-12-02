import unittest

from nexora.providers.ollama_provider import parse_ollama_stream_line


class OllamaStreamParserTests(unittest.TestCase):
    def test_extracts_content_chunk(self):
        line = '{"message":{"role":"assistant","content":"Hello"},"done":false}'
        self.assertEqual(parse_ollama_stream_line(line), ("Hello", False))

    def test_detects_final_chunk(self):
        line = '{"message":{"role":"assistant","content":"!"},"done":true}'
        self.assertEqual(parse_ollama_stream_line(line), ("!", True))

    def test_ignores_empty_lines(self):
        self.assertEqual(parse_ollama_stream_line(""), ("", False))
        self.assertEqual(parse_ollama_stream_line("   "), ("", False))


if __name__ == "__main__":
    unittest.main()
