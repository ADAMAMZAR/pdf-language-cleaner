# Strike / Out — PPTX Language Cleaner

A tool that strips a chosen foreign language's text from a PowerPoint
(`.pptx`) file, leaving only the English content. Available as a CLI script
and as a small web app.

## Why

Some decks contain English + translation pairs, where the foreign-language
text appears as its own paragraph or line within a text box, table cell, or
shape. This tool detects paragraphs containing characters specific to the
chosen language (diacritics, alphabets, etc. not used in English) and
removes them.

Supported languages: Vietnamese, French, German, Spanish, Portuguese,
Polish, Czech, Turkish, Russian, Greek. See [LANGUAGES.md](LANGUAGES.md) for
how to add more.

## Requirements

- Python 3.8+

Install dependencies:

```bash
pip install -r requirements.txt
```

## Web app

Backend (FastAPI + uvicorn):

```bash
uvicorn backend.server:app --reload
```

Frontend (React + TypeScript, in a separate terminal):

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173, choose a language from the dropdown, drop in a
`.pptx` file, and download the cleaned result. Files are processed in memory
and not stored — no database involved. The Vite dev server proxies `/api`
requests to the backend on port 8000.

## CLI usage

```bash
python main.py input.pptx output.pptx [language_code]
```

- `input.pptx` — the source presentation containing mixed-language text
- `output.pptx` — where the cleaned presentation will be saved
- `language_code` — optional, defaults to `vi` (Vietnamese). One of: `vi`,
  `fr`, `de`, `es`, `pt`, `pl`, `cs`, `tr`, `ru`, `el`

## How it works

For each slide (including grouped shapes, tables, and speaker notes), the
tool:

1. Splits each paragraph into lines (delimited by soft line breaks `<a:br>`).
2. Checks each line/paragraph for characters specific to the selected
   language.
3. Removes lines/paragraphs identified as that language, while preserving
   the surrounding XML structure and English content.

## Limitations

- Chart titles and category labels are not processed.
- Detection relies on language-specific diacritics/alphabets; languages
  written in plain ASCII (e.g. Indonesian) aren't currently supported this
  way — see [LANGUAGES.md](LANGUAGES.md) for an auto-detect alternative.
