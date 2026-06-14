"""
Strip Vietnamese text from a PPTX file.

Assumes the deck mixes English and Vietnamese (translation) text, where the
Vietnamese text appears as its own paragraph(s)/line(s) within text boxes,
table cells, or as separate shapes. This script detects paragraphs that
contain Vietnamese-specific characters (diacritics not used in English) and
removes them, leaving only the English content.

Usage:
    python main.py input.pptx output.pptx

Requires:
    pip install python-pptx
"""

import sys
import re

from pptx import Presentation


# Characters (lower + upper case) that only appear in Vietnamese, not English.
# If a paragraph contains any of these, it's treated as Vietnamese text.
_VIETNAMESE_CHARS = (
    "àáảãạăằắẳẵặâầấẩẫậ"
    "èéẻẽẹêềếểễệ"
    "ìíỉĩị"
    "òóỏõọôồốổỗộơờớởỡợ"
    "ùúủũụưừứửữự"
    "ỳýỷỹỵ"
    "đ"
)
_VIETNAMESE_CHARS += _VIETNAMESE_CHARS.upper()

_VIETNAMESE_RE = re.compile("[" + re.escape(_VIETNAMESE_CHARS) + "]")


def is_vietnamese(text: str) -> bool:
    """Return True if the text contains Vietnamese-specific characters."""
    return bool(_VIETNAMESE_RE.search(text))


def strip_vietnamese_from_text_frame(text_frame):
    """Remove paragraphs containing Vietnamese text from a text frame.

    Operates directly on the underlying XML so that line breaks (<a:br>)
    inside a single paragraph are also handled correctly.
    """
    txBody = text_frame._txBody
    nsmap = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}

    paragraphs = txBody.findall("a:p", nsmap)

    for p in paragraphs:
        # Split paragraph into "lines" delimited by <a:br> elements, since
        # English/Vietnamese pairs are often separated by soft line breaks
        # within the same paragraph rather than separate paragraphs.
        children = list(p)
        line_groups = []
        current = []
        for child in children:
            tag = child.tag.split("}")[-1]
            if tag == "br":
                line_groups.append(("line", current, child))
                current = []
            else:
                current.append(child)
        line_groups.append(("line", current, None))

        if len(line_groups) > 1:
            # Multiple lines in one paragraph: drop Vietnamese lines and
            # their trailing <a:br>, keep the rest.
            kept_children = []
            for content_elems, br_elem in [(g[1], g[2]) for g in line_groups]:
                line_text = "".join(
                    (run.find("a:t", nsmap).text or "")
                    for run in content_elems
                    if run.tag.endswith("}r") and run.find("a:t", nsmap) is not None
                )
                if line_text.strip() and is_vietnamese(line_text):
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
            if para_text.strip() and is_vietnamese(para_text):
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


def process_presentation(input_path: str, output_path: str):
    prs = Presentation(input_path)

    for slide in prs.slides:
        for shape in iter_shapes(slide.shapes):
            if shape.has_text_frame:
                strip_vietnamese_from_text_frame(shape.text_frame)

            if shape.has_table:
                for row in shape.table.rows:
                    for cell in row.cells:
                        strip_vietnamese_from_text_frame(cell.text_frame)

            if shape.has_chart:
                # Chart titles / category labels are not handled here.
                pass

        # Also clean speaker notes, if present.
        if slide.has_notes_slide:
            notes_tf = slide.notes_slide.notes_text_frame
            strip_vietnamese_from_text_frame(notes_tf)

    prs.save(output_path)
    print(f"Saved cleaned presentation to: {output_path}")


def main():
    if len(sys.argv) != 3:
        print("Usage: python main.py <input.pptx> <output.pptx>")
        sys.exit(1)

    input_path = sys.argv[1]
    output_path = sys.argv[2]
    process_presentation(input_path, output_path)


if __name__ == "__main__":
    main()
