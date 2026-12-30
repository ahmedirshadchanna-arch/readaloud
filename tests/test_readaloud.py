import sys
import tempfile
import unittest
import wave
import zipfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import extract
import readaloud


class FakeVoice:
    """Stands in for Piper: 100 samples per paragraph."""

    def synthesize(self, text, syn_config=None):
        if text == "fail":
            raise RuntimeError("engine error")
        if text != "silent":
            yield SimpleNamespace(sample_channels=1, sample_width=2, sample_rate=1000,
                                  audio_int16_bytes=b"\x01\x00" * 100)


DOCX = (
    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
    "<w:p><w:r><w:t>Hello </w:t></w:r><w:r><w:t>class</w:t><w:tab/><w:t>one</w:t></w:r></w:p>"
    "<w:p/><w:p><w:r><w:delText>removed</w:delText><w:t>Bye</w:t></w:r></w:p></w:body></w:document>"
)


class Tests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def write(self, name, text):
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_text_paragraphs(self):
        path = self.write("a.txt", "one\nwrapped line\n\n\ntwo\n")
        self.assertEqual(extract.read(path), ["one wrapped line", "two"])

    def test_markdown_marks_are_not_read(self):
        path = self.write("a.md", "# Title\n\nSee **the** [guide](http://x.y).\n\n```\ncode()\n```\n\n- item\n")
        self.assertEqual(extract.read(path), ["Title", "See the guide.", "item"])

    def test_docx(self):
        path = self.folder / "a.docx"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml", DOCX)
        self.assertEqual(extract.read(path), ["Hello class one", "Bye"])
        with self.assertRaises(extract.ExtractError):
            extract.read(self.write("b.docx", "not a zip"))

    def test_wav_has_speech_and_pause(self):
        out = self.folder / "a.wav"
        readaloud.speak(FakeVoice(), ["one", "two"], out, pause=0.5)
        with wave.open(str(out)) as wav:
            self.assertEqual((wav.getframerate(), wav.getnframes()), (1000, 100 + 500 + 100))

    def test_failure_leaves_no_file(self):
        out = self.folder / "a.wav"
        for paragraphs, error in ((["one", "fail"], RuntimeError), (["fail"], RuntimeError), (["silent"], readaloud.SpeechError)):
            with self.assertRaises(error):
                readaloud.speak(FakeVoice(), paragraphs, out)
            self.assertEqual(list(self.folder.iterdir()), [])

    def test_missing_voice_and_preview(self):
        with self.assertRaisesRegex(readaloud.SpeechError, "download_voices"):
            readaloud.load_voice(self.folder / "none.onnx")
        self.assertEqual(readaloud.main([str(self.write("a.txt", "hi")), "--preview"]), 0)
        self.assertEqual(readaloud.main([str(self.folder / "a.txt")]), 1)


if __name__ == "__main__":
    unittest.main()
