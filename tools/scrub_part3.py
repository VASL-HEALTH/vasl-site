"""Part 3 scrub for vasl-site: text nodes, alt/title/content/aria-label values and JSON-LD only."""
import re, pathlib, sys

CDS = "VLAP is clinical decision support. It surfaces the language behind each signal, and the clinician decides."

# Applied to the whole raw file first (statements that may span inline tags are matched loosely).
RAW = [
    (r"(?:VLAP is |It is )?[Nn]on-device clinical decision support under (?:Section 3060 of the 21st Century Cures Act|the 21st Century Cures Act, Section 3060)(?:, built to support clinical judgment, not substitute for it)?\.", CDS),
    (r"VLAP is classified as clinical decision support software, not a medical device under current FDA guidance\.", CDS),
    (r"Non-[Dd]evice [Cc]linical [Dd]ecision [Ss]upport", "Clinical Decision Support"),
    (r"non-device clinical decision support", "clinical decision support"),
    (r"Not a Medical Device", "Clinical Decision Support"),
    (r"Section 3060", "Clinical decision support"),
    (r"That(?:’|&rsquo;|&#8217;|&#x2019;|')s why it works for everyone else\.\s*", ""),
]

# Text-level rewrites, most specific first. (pattern, replacement); case of first letter is preserved.
TEXT = [
    (r"\btrained to detect\b", "built to surface"),
    (r"\bdoes detect\b", "does surface"),
    (r"\bit never diagnoses\b", "it never makes a diagnosis"),
    (r"\bnever determines, diagnoses, decides\b", "never determines, makes a diagnosis, decides"),
    (r"\bsuggest diagnoses\b", "suggest a diagnosis"),
    (r"\b(HIPAA|competency|clinical staff|clinical|staff HIPAA|staff) training\b", r"\1 education"),
    (r"\bmore training\b", "more education"),
    (r"\bclinicians are trained to\b", "clinicians are taught to"),
    (r"\bclinical training\b", "clinical education"),
    (r"\ba trained reviewer\b", "a skilled reviewer"),
    (r"\breal training\b", "real preparation"),
    (r"\bculturally trained models\b", "culturally built models"),
    (r"\bsynthetic-trained\b", "synthetic-built"),
    (r"\btraining (data|corpus|set|samples|distribution|curricula|runs|methodology|breakdown|pages)\b",
     lambda m: {"data": "source data", "corpus": "development corpus", "set": "development set",
                "samples": "annotated samples", "distribution": "development distribution",
                "curricula": "education curricula", "runs": "build runs", "methodology": "build methodology",
                "breakdown": "build breakdown", "pages": "build pages"}[m.group(1).lower()]),
    (r"\bNLP training\b", "NLP source"),
    (r"\bbase training\b", "base build"),
    (r"\bfrom training\b", "from development"),
    (r"\btraining a language\b", "building a language"),
    (r"\btraining\b", "development"),
    (r"\b(have|has|had|was|were|are|is|be|been|being) trained\b", r"\1 built"),
    (r"\bnever been trained\b", "never been built"),
    (r"\btrained\b", "built"),
    (r"\btrain\b", "build"),
    (r"\bNot Diagnoses\b", "Not a Diagnosis"),
    (r"\bassign diagnoses\b", "assign a diagnosis"),
    (r"\bnever diagnoses\b", "never makes a diagnosis"),
    (r"\bdetections\b", "surfaced signals"),
    (r"\bdetectable\b", "visible"),
    (r"\bearly-detection\b", "early-identification"),
    (r"\bPII detection\b", "PII identification"),
    (r"\bdetection\b", "surfacing"),
    (r"\bdetecting\b", "surfacing"),
    (r"\bdetected\b", "surfaced"),
    (r"\bdetects\b", "surfaces"),
    (r"\bdetect\b", "surface"),
    (r"\bdiagnoses\b(?= (?:or|it|anyone|a |the |any))", "makes a diagnosis"),
]

def _case(rep, orig):
    if callable(rep):
        return rep
    def f(m):
        out = m.expand(rep)
        return out[:1].upper() + out[1:] if m.group(0)[:1].isupper() else out
    return f

def text_sub(s):
    for pat, rep in TEXT:
        s = re.sub(pat, _case(rep, None) if not callable(rep) else
                   (lambda r: (lambda m: (r(m)[:1].upper() + r(m)[1:]) if m.group(0)[:1].isupper() else r(m)))(rep),
                   s, flags=re.I)
    return s

ATTR = re.compile(r'(\b(?:alt|title|content|aria-label)=")([^"]*)(")', re.I)
BLOCK = re.compile(r"(<style\b.*?</style\b[^>]*>|<script\b(?![^>]*ld\+json).*?</script\b[^>]*>)", re.S | re.I)

def process(html):
    for pat, rep in RAW:
        html = re.sub(pat, rep, html)
    out = []
    for part in BLOCK.split(html):
        if BLOCK.fullmatch(part or ""):
            out.append(part); continue
        pieces = re.split(r"(<[^>]+>)", part)
        for i, p in enumerate(pieces):
            if p.startswith("<"):
                pieces[i] = ATTR.sub(lambda m: m.group(1) + text_sub(m.group(2)) + m.group(3), p)
            else:
                pieces[i] = text_sub(p)
        out.append("".join(pieces))
    return "".join(out)

changed = 0
for f in sorted(pathlib.Path("site").rglob("*.html")):
    s = f.read_text(encoding="utf-8")
    n = process(s)
    if n != s:
        with open(f, "w", encoding="utf-8", newline="") as fh:
            fh.write(n)
        changed += 1
print("files changed", changed)
