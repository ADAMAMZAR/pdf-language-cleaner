# PDF/PPTX Language Cleaner

A small script that strips Vietnamese translation text from a PowerPoint
(`.pptx`) file, leaving only the English content.

## Why

Some decks contain English + Vietnamese translation pairs, where the
Vietnamese text appears as its own paragraph or line within a text box,
table cell, or shape. This script detects paragraphs containing
Vietnamese-specific characters (diacritics not used in English) and removes
them.

## Requirements

- Python 3.8+
- [python-pptx](https://python-pptx.readthedocs.io/)

Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.py input.pptx output.pptx
```

- `input.pptx` — the source presentation containing mixed English/Vietnamese text
- `output.pptx` — where the cleaned presentation will be saved

## How it works

For each slide (including grouped shapes, tables, and speaker notes), the
script:

1. Splits each paragraph into lines (delimited by soft line breaks `<a:br>`).
2. Checks each line/paragraph for Vietnamese-specific characters.
3. Removes lines/paragraphs identified as Vietnamese, while preserving the
   surrounding XML structure and English content.

## Limitations

- Chart titles and category labels are not processed.
- Detection relies on Vietnamese diacritical characters; plain-ASCII
  Vietnamese text (rare) won't be detected.
