# Supporting Other Languages

`main.py` detects Vietnamese via a hardcoded set of diacritic characters
(`_VIETNAMESE_CHARS`). To strip a different language instead, swap that
character set — or use automatic language detection for "any language".

## Option 1: Character-set swap (fast, no dependencies)

Replace `_VIETNAMESE_CHARS` in `main.py` with characters unique to your
target language. Examples:

| Language | Unique characters (diacritics) |
|----------|--------------------------------|
| Vietnamese | `àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ` |
| French | `àâæçéèêëîïôœùûüÿ` |
| German | `äöüß` |
| Spanish | `áéíóúñü¿¡` |
| Portuguese | `áàâãçéêíóôõú` |
| Polish | `ąćęłńóśźż` |
| Czech | `áčďéěíňóřšťúůýž` |
| Turkish | `çğıİöşü` |
| Russian (Cyrillic) | `а-яёА-ЯЁ` (whole Cyrillic block) |
| Greek | `α-ωΑ-Ω` |

Steps:

1. Pick the table row for the language you want to **remove**.
2. Replace the string assigned to `_VIETNAMESE_CHARS` (and the rename
   `is_vietnamese` → `is_target_language` if you like).
3. Run as before: `python main.py input.pptx output.pptx`.

This works well when the "extra" language uses characters/diacritics not
present in English (most accented Latin scripts, Cyrillic, Greek, CJK, etc.).

## Option 2: Auto-detect any language (general solution)

For a version that strips **any** non-English language automatically
(without hardcoding character sets), use a language-detection library such
as [`langdetect`](https://pypi.org/project/langdetect/) or
[`langid`](https://pypi.org/project/py3langid/):

```bash
pip install langdetect
```

Then replace `is_vietnamese()` with a check like:

```python
from langdetect import detect

def is_target_language(text: str, keep_lang: str = "en") -> bool:
    """Return True if text is NOT written in `keep_lang`."""
    text = text.strip()
    if not text:
        return False
    try:
        return detect(text) != keep_lang
    except Exception:
        # Too short / ambiguous to detect — assume it's fine to keep.
        return False
```

Notes:

- `langdetect` needs a few words of text to be reliable; very short
  lines/labels may be misclassified. Keep a minimum length check
  (e.g. `len(text) >= 4`) before trusting the result.
- `keep_lang` uses ISO 639-1 codes (`"en"`, `"fr"`, `"de"`, `"vi"`, etc.) —
  set it to whichever language you want to **keep**.
- This approach removes the need for the `_VIETNAMESE_RE` regex entirely
  and works for mixed-language decks regardless of script.

## Choosing between the two

- **Character-set swap**: fastest, zero extra dependencies, very accurate
  for languages with distinct diacritics/scripts.
- **Auto-detect**: one code path for *any* language pair, but slower and
  less reliable on short strings (titles, bullet fragments, single words).
