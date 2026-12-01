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
                     r"in place of a (traditional )?postdoc|not open to a student", re.I)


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
    if NOT_PHD.search(text) or re.match(r"\s*no\b", name, re.I):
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
