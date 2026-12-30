"""ReadAloud: turn a document into speech on your own computer with Piper."""
import argparse
import os
import sys
import wave
from pathlib import Path

import extract
from offline import no_network

INSTALL_HELP = "Piper is not installed. Run:  pip install piper-tts"


class SpeechError(Exception):
    pass


def load_voice(path, speed=1.0):
    """Return (voice, options). Nothing is downloaded."""
    path = Path(path)
    for needed in (path, Path(f"{path}.json")):
        if not needed.is_file():
            raise SpeechError(
                f"Voice file not found: {needed}\n"
                "Download a voice once, with internet:  "
                "python -m piper_tts.download_voices en_US-lessac-medium --data-dir voices"
            )
    try:
        try:
            from piper_tts import PiperVoice, SynthesisConfig
        except ImportError:
            from piper import PiperVoice, SynthesisConfig  # older releases
    except ImportError:
        raise SpeechError(INSTALL_HELP) from None
    voice = PiperVoice.load(str(path))
    return voice, None if speed == 1.0 else SynthesisConfig(length_scale=1 / speed)


def speak(voice, paragraphs, out, options=None, pause=0.6, progress=None):
    """Write all paragraphs into one WAV file. `voice` needs Piper's synthesize() method."""
    out = Path(out)
    part = out.with_name(out.name + ".part")
    audio_format = None
    try:
        with wave.open(str(part), "wb") as wav:
            # Placeholder format, so that an engine error is reported as itself when the file closes.
            wav.setparams((1, 2, 22050, 0, "NONE", "not compressed"))
            for number, paragraph in enumerate(paragraphs, 1):
                silence = audio_format is not None
                for chunk in voice.synthesize(paragraph, syn_config=options):
                    if audio_format is None:
                        audio_format = (chunk.sample_channels, chunk.sample_width, chunk.sample_rate)
                        wav.setnchannels(audio_format[0])
                        wav.setsampwidth(audio_format[1])
                        wav.setframerate(audio_format[2])
                    if silence:
                        channels, width, rate = audio_format
                        wav.writeframes(bytes(int(rate * pause) * channels * width))
                        silence = False
                    wav.writeframes(chunk.audio_int16_bytes)
                if progress:
                    progress(number, len(paragraphs))
        if audio_format is None:
            raise SpeechError("The voice produced no sound. Is it a voice for the document's language?")
        os.replace(part, out)
    finally:
        part.unlink(missing_ok=True)


def play(path):
    if sys.platform != "win32":
        print(f"Open {path} in your audio player. (--play works on Windows only.)")
        return
    import winsound

    winsound.PlaySound(str(path), winsound.SND_FILENAME)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read a document aloud, offline.")
    parser.add_argument("file", help=".txt, .md, .docx or .pdf")
    parser.add_argument("--voice", help="Piper voice file (.onnx); or set READALOUD_VOICE")
    parser.add_argument("-o", "--out", help="WAV file (default: document name with .wav)")
    parser.add_argument("--speed", type=float, default=1.0, help="0.5 (slow) to 2.0 (fast)")
    parser.add_argument("--preview", action="store_true", help="only show the text that would be read")
    parser.add_argument("--play", action="store_true", help="play the result (Windows)")
    parser.add_argument("--force", action="store_true", help="replace an existing WAV file")
    args = parser.parse_args(argv)

    try:
        paragraphs = extract.read(args.file, warn=lambda text: print(text, file=sys.stderr))
        if not paragraphs:
            raise SpeechError("No readable text in this file.")
        if args.preview:
            print("\n\n".join(paragraphs))
            return 0
        if not 0.5 <= args.speed <= 2.0:
            raise SpeechError("--speed must be between 0.5 and 2.0.")
        voice_file = args.voice or os.environ.get("READALOUD_VOICE")
        if not voice_file:
            raise SpeechError("Choose a voice with --voice path/to/voice.onnx (see the README).")
        out = Path(args.out) if args.out else Path(args.file).with_suffix(".wav")
        if out.exists() and not args.force:
            raise SpeechError(f"{out} already exists. Use --force to replace it.")
        with no_network():
            voice, options = load_voice(voice_file, args.speed)
            speak(voice, paragraphs, out, options,
                  progress=lambda done, total: print(f"  paragraph {done} of {total}", file=sys.stderr))
    except (extract.ExtractError, SpeechError) as error:
        print(error, file=sys.stderr)
        return 1
    except Exception as error:  # damaged voice files, disk errors and engine errors
        print(f"Could not create speech: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    print("Saved", out)
    if args.play:
        play(out)
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")
    sys.exit(main())
