"""Same no-versioning rationale as ocr_ingestion/prompts.py."""

PALM_EXTRACTION_PROMPT = (
    "This is a photo of a person's palm, submitted for a palmistry reading. "
    "Describe what you can see for each of the four major lines — heart "
    "line, head line, life line, and fate line — in terms of their visible "
    "characteristics (length, depth, curvature, breaks, if present). "
    "Describe what is visually present; do not make diagnostic, medical, "
    "or predictive claims. Also give a brief overall impression of the "
    "palm's visible features. If a line isn't clearly visible in the "
    "photo, use null for that field rather than guessing."
)
