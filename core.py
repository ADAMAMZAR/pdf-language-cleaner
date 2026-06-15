"""
Shared logic for stripping a chosen language's text from a PPTX file.

Each entry in LANGUAGES maps a language code to a human-readable name and a
regex character-class fragment containing characters that are unique to that
language (diacritics, alphabets, etc. not used in English). Any paragraph or
line containing one of these characters is treated as "foreign" and removed.
"""

import re

from pptx import Presentation


_VI = "àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ"
_FR = "àâæçéèêëîïôœùûüÿ"
_DE = "äöüß"
_ES = "áéíóúñü¿¡"
_PT = "áàâãçéêíóôõú"
_PL = "ąćęłńóśźż"
_CS = "áčďéěíňóřšťúůýž"
_TR = "çğıİöşü"

LANGUAGES = {
    "vi": {"name": "Vietnamese (Tiếng Việt)", "pattern": _VI + _VI.upper()},
    "fr": {"name": "French (Français)", "pattern": _FR + _FR.upper()},
    "de": {"name": "German (Deutsch)", "pattern": _DE + _DE.upper()},
    "es": {"name": "Spanish (Español)", "pattern": _ES + _ES.upper()},
    "pt": {"name": "Portuguese (Português)", "pattern": _PT + _PT.upper()},
    "pl": {"name": "Polish (Polski)", "pattern": _PL + _PL.upper()},
    "cs": {"name": "Czech (Čeština)", "pattern": _CS + _CS.upper()},
    "tr": {"name": "Turkish (Türkçe)", "pattern": _TR + _TR.upper()},
    "ru": {"name": "Russian (Русский)", "pattern": "а-яёА-ЯЁ"},
    "el": {"name": "Greek (Ελληνικά)", "pattern": "α-ωΑ-Ω"},
}


def build_pattern(lang_key: str) -> re.Pattern:
    """Build a compiled regex that matches characters unique to a language."""
    return re.compile("[" + LANGUAGES[lang_key]["pattern"] + "]")


def strip_language_from_text_frame(text_frame, pattern: re.Pattern):
    """Remove paragraphs/lines matching `pattern` from a text frame.

    Operates directly on the underlying XML so that line breaks (<a:br>)
    inside a single paragraph are also handled correctly.
    """
    txBody = text_frame._txBody
    nsmap = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}

    paragraphs = txBody.findall("a:p", nsmap)

    for p in paragraphs:
        # Split paragraph into "lines" delimited by <a:br> elements, since
        # English/foreign-language pairs are often separated by soft line
        # breaks within the same paragraph rather than separate paragraphs.
        children = list(p)
        line_groups = []
        current = []
        for child in children:
            tag = child.tag.split("}")[-1]
            if tag == "br":
                line_groups.append((current, child))
                current = []
            else:
                current.append(child)
        line_groups.append((current, None))

        if len(line_groups) > 1:
            # Multiple lines in one paragraph: drop matching lines and
            # their trailing <a:br>, keep the rest.
            kept_children = []
            for content_elems, br_elem in line_groups:
                line_text = "".join(
                    (run.find("a:t", nsmap).text or "")
                    for run in content_elems
                    if run.tag.endswith("}r") and run.find("a:t", nsmap) is not None
                )
                if line_text.strip() and pattern.search(line_text):
                    continue
                kept_children.extend(content_elems)
                if br_elem is not None:
                    kept_children.append(br_elem)

            # Remove trailing dangling <a:br> if the last line was dropped.
            while kept_children and kept_children[-1].tag.endswith("}br"):
                kept_children.pop()

            # Rebuild paragraph children, preserving non a:r/a:br elements
            # (e.g. <a:pPr>) that appear before the runs.
            pPr = p.find("a:pPr", nsmap)
            for child in list(p):
                tag = child.tag.split("}")[-1]
                if tag in ("r", "br"):
                    p.remove(child)
            for elem in kept_children:
                p.append(elem)

            remaining_text = "".join(
                (run.find("a:t", nsmap).text or "")
                for run in p.findall("a:r", nsmap)
                if run.find("a:t", nsmap) is not None
            )
            if not remaining_text.strip() and pPr is None:
                # Empty paragraph with nothing useful left; remove it,
                # unless it's the only paragraph (handled below).
                if len(paragraphs) > 1:
                    txBody.remove(p)
        else:
            # Single line paragraph: check whole paragraph text.
            para_text = "".join(
                (run.find("a:t", nsmap).text or "")
                for run in p.findall("a:r", nsmap)
                if run.find("a:t", nsmap) is not None
            )
            if para_text.strip() and pattern.search(para_text):
                if len(paragraphs) > 1:
                    txBody.remove(p)
                else:
                    # Last remaining paragraph: clear its text instead of
                    # removing the element entirely (keeps valid XML).
                    for run in p.findall("a:r", nsmap):
                        t = run.find("a:t", nsmap)
                        if t is not None:
                            t.text = ""

    # Re-fetch in case all original paragraphs were removed (shouldn't
    # happen since we always keep at least one, but guard anyway).
    if not txBody.findall("a:p", nsmap):
        from pptx.oxml.ns import qn
        p = txBody.makeelement(qn("a:p"), {})
        txBody.append(p)


def iter_shapes(shapes):
    """Recursively yield shapes, descending into group shapes."""
    for shape in shapes:
        if shape.shape_type == 6:  # MSO_SHAPE_TYPE.GROUP
            yield from iter_shapes(shape.shapes)
        else:
            yield shape


def process_presentation(input_path: str, output_path: str, lang_key: str):
    if lang_key not in LANGUAGES:
        raise ValueError(f"Unknown language code: {lang_key!r}")

    pattern = build_pattern(lang_key)
    prs = Presentation(input_path)

    for slide in prs.slides:
        for shape in iter_shapes(slide.shapes):
            if shape.has_text_frame:
                strip_language_from_text_frame(shape.text_frame, pattern)

            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        strip_language_from_text_frame(cell.text_frame, pattern)

        # Also clean speaker notes, if present.
        if slide.has_notes_slide:
            notes_tf = slide.notes_slide.notes_text_frame
            strip_language_from_text_frame(notes_tf, pattern)

    prs.save(output_path)
