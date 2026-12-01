"""Which programs count: internships, fellowships and visiting / collaboration roles that
PhD students or candidates can apply to. Excludes postdoc-only, faculty-only and undergrad-only
programs, and courses / workshops / summer schools.

Used by refresh.py (sets program["phd_ok"]) and digest.py; the site hides phd_ok == False.
"""
import re

KIND_OK = {"internship", "fellowship", "visiting", "student researcher", "residency", "collaboration", "exchange"}
KIND_NO = {"course", "workshop", "summer school", "summer_school", "conference", "award", "prize"}
NAME_OK = re.compile(r"\bintern(ship)?s?\b|fellow|visit|exchange|collaborat|student researcher|placement|secondment|residen", re.I)
PHD = re.compile(r"ph\.?\s?d\.?\s*(student|candidate|level|program|researcher|intern)|doctoral (student|candidate|program|internship|researcher)|"
                 r"enrol(l)?(ed|ment|ment) in an? (ph\.?d|doctoral)|graduate and professional students|current(ly)? (enrolled )?(ph\.?d|doctoral)|graduate student|grad student|"
                 r"pursuing a (ph\.?d|doctorate)|dphil student", re.I)
POSTDOC = re.compile(r"post-?doc|post-?doctoral|completed (a |their |your )?(ph\.?d|doctorate)|ph\.?d\.? (is )?required|"
                     r"(hold|have|holding) a (ph\.?d|doctorate)|after (their|the|your) ph\.?d|within \d+ years of (their|the|your) ph\.?d|"
                     r"early[- ]career (researcher|scientist)s?\b", re.I)
FACULTY = re.compile(r"faculty|\bpi[- ]level|principal investigator|professors?\b", re.I)
UNDERGRAD = re.compile(r"undergrad", re.I)
NOT_PHD = re.compile(r"undergraduates? only|not (open to|for) (a |the )?(current |first-year )?(ph\.?d|doctoral|students)|"
                     r"ph\.?d students? (cannot|can't) apply|recent (ph\.?d )?graduates|ph\.?d graduates|already hold a ph\.?d|"
                     r"in place of a (traditional )?postdoc|not open to a student|not suitable for (a )?(first-year )?ph\.?d|"
                     r"probably a postdoc", re.I)
ADMISSION = re.compile(r"\bph\.?d program(me)?\b|international ph\.?d|\d-year ph\.?d", re.I)   # PhD admissions, not opportunities


def phd_ok(p: dict) -> bool:
    aud = (p.get("audience") or "").lower()
    if aud in ("postdoc", "faculty", "undergraduate", "masters"):
        return False
    kind = (p.get("type") or "other").lower().strip()
    name = p.get("name") or ""
    if kind in KIND_NO:
        return False
    if kind not in KIND_OK and not NAME_OK.search(name):
        return False
    text = " ".join(str(p.get(k) or "") for k in ("name", "eligibility", "requirements"))
    elig = p.get("eligibility") or ""
    if NOT_PHD.search(text) or re.match(r"\s*no\b", name, re.I) or ADMISSION.search(name):
        return False
    phd = bool(PHD.search(text)) or aud in ("phd", "mixed")
    if POSTDOC.search(elig) and not PHD.search(elig):
        return False
    if POSTDOC.search(name) and not PHD.search(name):
        return False
    if POSTDOC.search(text) and not phd:
        return False
    if FACULTY.search(p.get("eligibility") or "") and not phd:
        return False
    if UNDERGRAD.search(text) and not phd:
        return False
    if kind == "residency" and not phd:
        return False
    return True


# ---------------------------------------------------------------- field + recency + industry graduates
import datetime as _dt

INDUSTRY = {"bigtech", "biotech", "startup", "oncobiotech"}
BIO = re.compile(r"bioinformat|comput\w* bio|genom|biolog|bio\b|biomed|life science|protein|drug discovery|therapeutic|"
                 r"cancer|oncolog|tumou?r|cell\b|cellular|molecular|sequenc|ngs\b|translational|clinical|immun|antibod|"
                 r"health\s*(and|&)\s*bio|biotech|pharma|organism|wet[- ]lab|assay|crispr|biosciences?", re.I)
OFF_FIELD = re.compile(r"software (engineer|develop)|data engineer|biostatistic|statistical programming|\banalyst\b|"
                       r"\bsafety\b|security|finance|marketing|sales|legal|business|product manag|\bux\b|design co-op|"
                       r"chemistry intern|fair chemistry|large language model|gen ?ai\b|generative ai|literature mining|"
                       r"general ml|not a bio|not biology", re.I)
FIELDS_OK = {"bioinformatics", "computational biology", "biology", "comp bio", "computational biology / ml for biology"}
GRAD = re.compile(r"graduate|master'?s|\bms\b|m\.sc|msc|ms/ph\.?d|ph\.?d", re.I)
STALE_PHRASE = re.compile(r"(?:only date|latest edition|last (?:posting|edition|cycle)|posting) (?:i )?(?:found )?(?:was |is )?(?:from |in )?(20\d\d)", re.I)


def recent(p: dict, today: _dt.date | None = None) -> bool:
    """Drop past-cycle programs: old posted dates, or names/dates that only mention past years."""
    today = today or _dt.date.today()
    if p.get("deadline") and p["deadline"] < today.isoformat():
        return False
    posted = p.get("posted")
    if posted:
        try:
            if (today - _dt.date.fromisoformat(posted[:10])).days > 183:
                return False
        except ValueError:
            pass
    head = f"{p.get('name') or ''} {p.get('deadline_text') or ''}"
    head = re.sub(r"\bno [^;)]*?(posting|cycle|edition)[^;)]*", "", head, flags=re.I)   # "no 2027 posting found"
    years = [int(y) for y in re.findall(r"\b(20\d\d)\b", head)]
    if years and max(years) < today.year:
        return False
    if years and max(years) == today.year and today.month >= 9 and re.search(r"summer|spring", p.get("name") or "", re.I):
        return False          # e.g. a "Summer 2026" posting seen in the autumn of 2026
    m = STALE_PHRASE.search(head)
    if m and int(m.group(m.lastindex)) < today.year:
        return False
    return True


def in_field(p: dict, category: str) -> bool:
    f = (p.get("field") or "").lower().strip()
    if f and f not in FIELDS_OK:
        return False
    text = " ".join(str(p.get(k) or "") for k in ("name", "requirements"))
    if OFF_FIELD.search(p.get("name") or ""):
        return False
    if category in ("bigtech",):      # general tech companies: the program itself must be about biology
        return bool(BIO.search(p.get("name") or "")) or f in FIELDS_OK
    return True                        # bio companies / institutions: bio context by default


def in_scope(p: dict, category: str = "") -> bool:
    """Final rule for the site and email."""
    if not recent(p) or not in_field(p, category):
        return False
    if re.match(r"\s*no\b", p.get("name") or "", re.I) or ADMISSION.search(p.get("name") or "") or NOT_PHD.search(" ".join(str(p.get(k) or "") for k in ("name", "eligibility"))):
        return False
    if phd_ok(p):
        return True
    # industry internships open to graduate students (MS or PhD) also count
    kind = (p.get("type") or "").lower()
    aud = (p.get("audience") or "").lower()
    if category in INDUSTRY and (kind in ("internship", "student researcher") or NAME_OK.search(p.get("name") or "")):
        text = " ".join(str(p.get(k) or "") for k in ("name", "eligibility", "requirements"))
        if aud in ("masters", "graduate") or (GRAD.search(text) and not NOT_PHD.search(text) and not POSTDOC.search(p.get("name") or "")):
            return True
    return False
