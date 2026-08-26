"""No versioning here (unlike reading_generation/prompts.py) — this is
a deliberate scope trim, not an oversight: extraction prompts are
short, single-purpose, and PROJECT.md's "always surface extracted
fields for user confirmation" is the real correctness safety net for
OCR (the user corrects any misread field before it's used), unlike
narrative text which is consumed as-is and where reproducibility of the
exact historical prompt actually matters.
"""

OCR_EXTRACTION_PROMPT = (
    "This is a screenshot of a kundali (Vedic birth chart) from some "
    "astrology app or website. Layouts vary widely between sources — "
    "look carefully for the birth details, which may be labeled "
    "differently (e.g. 'DOB', 'Birth Date', 'Date of Birth') or "
    "presented in a table, header, or form field.\n\n"
    "Extract: the person's name (if shown), birth date, birth time, "
    "and birth place. If a field isn't present or you can't read it "
    "confidently, use null for that field rather than guessing."
)
