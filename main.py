"""
Strip a chosen language's text from a PPTX file.

Assumes the deck mixes English and another language (translation) text,
where the foreign-language text appears as its own paragraph(s)/line(s)
within text boxes, table cells, or as separate shapes. This script detects
paragraphs containing characters specific to the chosen language and removes
them, leaving only the English content.

Usage:
    python main.py input.pptx output.pptx [language_code]

Language codes (default: vi): vi, fr, de, es, pt, pl, cs, tr, ru, el
See LANGUAGES.md for details and how to add more.

Requires:
    pip install -r requirements.txt
"""

import sys

from core import LANGUAGES, process_presentation


def main():
    if len(sys.argv) not in (3, 4):
        print("Usage: python main.py <input.pptx> <output.pptx> [language_code]")
        print(f"Available language codes: {', '.join(LANGUAGES)}")
        sys.exit(1)

    input_path = sys.argv[1]
    output_path = sys.argv[2]
    lang_key = sys.argv[3] if len(sys.argv) == 4 else "vi"

    if lang_key not in LANGUAGES:
        print(f"Unknown language code: {lang_key!r}")
        print(f"Available language codes: {', '.join(LANGUAGES)}")
        sys.exit(1)

    process_presentation(input_path, output_path, lang_key)
    print(f"Saved cleaned presentation to: {output_path}")


if __name__ == "__main__":
    main()
