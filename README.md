# ReadAloud

**Listen to your documents, without uploading them.**

Hearing a text helps people with reading difficulties or tired eyes, helps proofreading, and lets you revise while walking. ReadAloud turns a document into a WAV file on your own computer using [Piper](https://github.com/OHF-Voice/piper1-gpl).

## Features

- Reads `.txt`, `.md`, `.docx` and `.pdf`
- Adjustable speed, pauses between paragraphs
- `--preview` shows exactly what will be read
- Blocks internet connections while it speaks

## Setup (needs internet once)

Python 3.12:

```
pip install piper-tts
python -m piper_tts.download_voices en_US-lessac-medium --data-dir voices
```

With an older Piper release, use `python -m piper.download_voices`. Run `python -m piper_tts.download_voices` with no name to list voices and languages. A voice is two files, `.onnx` and `.onnx.json`; keep them together. For PDF files, also run `pip install pypdf`.

## Use

```
python readaloud.py example.md --preview
python readaloud.py example.md --voice voices/en_US-lessac-medium.onnx --play
python readaloud.py report.docx --voice voices/en_US-lessac-medium.onnx --speed 0.8 -o report.wav
```

You can set `READALOUD_VOICE` so you do not need `--voice` each time.

## How it works

`extract.py` pulls the paragraphs out of the file. `readaloud.py` gives each paragraph to Piper and joins the audio into one WAV file.

## Limits

- Names, abbreviations, numbers, equations and tables may be read badly. Speech quality depends on the voice and has not been measured here.
- Use a voice for the language of the document.
- Scanned PDFs contain pictures, not text, and need OCR first. PDF columns, headers and page numbers may be read out of order.
- Word headers, footers, footnotes and comments are not read.
- WAV files are large. Convert to MP3 with another program if needed.
- Some languages need extra Piper packages or data; with the internet blocked, those voices stop with an error.

## Licences

The code here is [MIT](LICENSE). Piper is **GPL-3.0-or-later**: if you distribute a package that includes it, the GPL applies to that package. Each voice has its own licence, given in its `MODEL_CARD`; some limit commercial use. Check before sharing audio.

## Run the tests

No installs or voices needed:

```
python -m unittest discover -s tests
```

## Ideas for contributions

- MP3 output
- Skip repeated page headers in PDFs
- A dictionary for how to say names

## License

[MIT](LICENSE)
