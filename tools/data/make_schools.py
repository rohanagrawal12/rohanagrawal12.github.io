#!/usr/bin/env python3
"""Builds the school lists that the quiz's school search box loads.

Run it from the repo folder, with the two input files (see "Where the input comes from" below):

    python3 -I tools/data/make_schools.py us_high_schools.json us_institutions.json          # writes the files
    python3 -I tools/data/make_schools.py us_high_schools.json us_institutions.json --check  # only checks, writes nothing
    python3 -I tools/data/make_schools.py --reclean   # no input files: tidies the names already in data/schools/ (see expand_name)

It writes, into data/schools/ (replacing what is there):
  z0.json ... z9.json   US high schools (public and private), split by the first digit of the school's ZIP code, so a
                        phone only downloads the part of the country it needs.
  colleges.json         colleges and universities (they have no ZIP code in the source, so there is one file).

Each file is a list of lines (JSON, no spaces):
  [name, city, state, zip, kind, id, website, alias]
  kind: "p" public school, "r" private school, "c" college. zip is "" for colleges. website is "" when unknown (the
  source only has web addresses for colleges). alias is only there for colleges that have one (UCLA, MIT, UT Austin).
  Lines are sorted biggest school first, so when two schools match a search equally the bigger one is listed first.

Where the input comes from: the open GitHub project CyberSkyline/schools, folder dist/. It builds the lists from the US
government's school files: the NCES public school directory (CCD), the NCES private school survey (PSS), and the college
lists of the Department of Education. Only these facts are used: name, city, state, ZIP, college web address and alias,
and the enrollment (only to sort). Nothing is sent anywhere and the page never loads these files until a person types.
The source says which schools to keep: public schools that offer any of grades 9 to 12, are not closed and have at least
10 students; private schools that offer any of grades 9 to 12 and have at least 10 students.

What this script does to the input (it is third-party data, so it is cleaned and checked, never trusted):
  - keeps only lines with a 5-digit ZIP code and a two-letter state, and drops control characters and < >
  - tidies the names: extra spaces, a lowercase "the" at the start, ALL CAPS names turned into normal capitals
  - writes the short forms in high school names out in full ("Reedy H S" -> "Reedy High School", "Acad" -> "Academy"),
    because a student types "high school" and the search only finds words that start with what was typed
  - keeps one line when the same name, city, state and ZIP appear twice (the biggest one)
  - keeps only web addresses that are a plain domain name, and writes them as https://domain
It then prints the numbers and stops with an error if something is not as expected (for example if The Village School in
Houston is missing, since the app relies on finding it).
"""
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "data", "schools")

# Words that stay lower case inside an ALL CAPS name, and short names that stay in capitals.
SMALL = {"and", "as", "but", "for", "if", "nor", "or", "so", "yet", "a", "an", "the", "at", "by", "in", "of", "off", "on",
         "per", "to", "up", "via"}
KEEP = {"HS", "STEM", "STEAM", "JROTC", "ROTC", "FAU", "FIU", "NC", "SU", "KIPP", "IB", "AP", "II", "III", "IV", "VI",
        "VII", "VIII", "IX", "XI", "XII", "USA", "US", "DC", "NYC", "NJ", "NY", "LA", "SF", "TX", "CA", "FL", "ECC",
        "CTE", "ISD", "UCLA", "MIT", "BYU", "UNC", "SRMI", "MAST", "DTCC", "LEAP", "SUNY", "CUNY", "UC", "UCF", "LSU",
        "TCU", "SMU", "NYU", "USC", "UT", "UW", "VCU"}
# Pieces of a name: a word (with an apostrophe inside it) or everything that is not a letter.
PIECE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?|[^A-Za-z]+")


def caps_word(w, first):
    """One word of an ALL CAPS name in normal capitals."""
    if "'" in w:
        a, b = w.split("'", 1)
        return caps_word(a, first) + "'" + (b.lower() if len(b) <= 2 else b.capitalize())
    if len(w) == 1 or w in KEEP:
        return w
    if w.lower() in SMALL and not first:
        return w.lower()
    return w.capitalize()


def caps_to_title(s):
    """ALL CAPS text in normal capitals: 'HIGH SCHOOL FOR LAW & PUBLIC SERVICE' -> 'High School for Law & Public Service'."""
    out, first = [], True
    for p in PIECE.findall(s):
        if p[0].isalpha():
            out.append(caps_word(p, first))
            first = False
        else:
            out.append(p)
    return "".join(out)


# Short forms in school names and what they stand for. Each rule is (what to find, what to write). They only touch whole
# words (and never a word joined to another by a hyphen, like the "Hs" in "Hs-adv"), and they leave "Jr" and "Sr" alone
# unless they come as a pair ("Jr/Sr") or just before "High", because "Jr" can also be part of a person's name.
_W = r"(?<![\w-])"           # not in the middle of a word or after a hyphen
_E = r"(?![\w-])"            # not followed by more of the word or a hyphen
ABBR = [
    # junior-senior and senior high schools written as one short word
    (re.compile(_W + r"J[ -]?SHS" + _E), "Junior-Senior High School"),
    (re.compile(_W + r"SHS" + _E), "Senior High School"),
    # "Jr/Sr", "Jr./Sr.", "Jr-sr", "Jr and Sr", "Jr, Sr": both words written out, the slash or hyphen kept as a slash
    (re.compile(_W + r"Jr\.?(\s*[/-]\s*|\s+and\s+|\s*&\s*|\s*,\s*)Sr\.?" + _E, re.I),
     lambda m: "Junior" + ("/" if m.group(1).strip() in ("/", "-") else m.group(1)) + "Senior"),
    # "Sr. High" (a lone "Jr" is left alone: "Martin Luther King Jr High" is a person's name, not a junior high)
    (re.compile(_W + r"Sr\.?(?=\s+High)"), "Senior"),
    # H S, H.S., Hs, HS: high school
    (re.compile(_W + r"(?:H\.\s?S\.?|H S|Hs|HS)" + _E), "High School"),
    # one word each
    (re.compile(_W + r"Schl?\.?" + _E), "School"),
    (re.compile(_W + r"Acads\.?" + _E), "Academies"),
    (re.compile(_W + r"Acad\.?" + _E), "Academy"),
    (re.compile(_W + r"C(?:n|t)tr\.?" + _E), "Center"),
    (re.compile(_W + r"Chtr\.?" + _E), "Charter"),
    (re.compile(_W + r"Comm\.?" + _E), "Community"),
    (re.compile(_W + r"Int(?:'|\u2019)?l\.?" + _E), "International"),
    (re.compile(_W + r"Lrn(?:g)?\.?" + _E), "Learning"),
    (re.compile(_W + r"Elem\.?" + _E), "Elementary"),
    (re.compile(_W + r"Dist\.?" + _E), "District"),
    (re.compile(_W + r"Inst\.?" + _E), "Institute"),
    (re.compile(_W + r"Educ\.?" + _E), "Education"),
]


def expand_name(name):
    """A high school's name with its short forms written out: 'Reedy H S' -> 'Reedy High School', 'Nashville Comm High
    School' -> 'Nashville Community High School'. Colleges are not touched (their names come in full)."""
    out = name
    for pat, rep in ABBR:
        out = pat.sub(rep, out)
    # "High School High School" can happen when a name already said it ("Central High Sch Hs"): say it once.
    out = re.sub(r"\b(High School)(?:\s+\1)+\b", r"\1", out)
    # "Central High Hs" would become "Central High High School": say "High" once.
    out = re.sub(r"\bHigh High School\b", "High School", out)
    return re.sub(r"\s+", " ", out).strip()


def tidy(s, limit, caps=True):
    """Cleans one text field: no control characters or angle brackets, one space between words, capitals fixed (not for
    an alias like UCLA, which is meant to be in capitals)."""
    s = unicodedata.normalize("NFC", str(s or ""))
    s = s.replace("`", "'").replace("~", "-").replace("^", "")
    s = re.sub(r"[\x00-\x1f\x7f<>]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    # An ALL CAPS name (no lower case letters, at least four capitals) becomes normal capitals.
    if caps and s.isascii() and not re.search("[a-z]", s) and len(re.findall("[A-Z]", s)) >= 4:
        s = caps_to_title(s)
    # A name that starts with a lower case "the" or "a" (the private school list does that): capital first letter.
    if caps:
        s = re.sub(r"^(the|a) ", lambda m: m.group(1).capitalize() + " ", s)
    return s[:limit].strip()


def domain(d):
    """A web address for a college from its domain name, or '' when the domain does not look like a plain domain."""
    d = str(d or "").strip().lower().rstrip(".")
    if re.fullmatch(r"[a-z0-9][a-z0-9-]*(\.[a-z0-9][a-z0-9-]*)*\.[a-z]{2,}", d) and len(d) <= 60:
        return "https://" + d
    return ""


def key(name, city, state, zip_):
    """What makes two lines the same school: the same name, city, state and ZIP, ignoring capitals and marks."""
    return (re.sub(r"[^a-z0-9]+", " ", name.lower()).strip(), city.lower(), state, zip_)


def build_high_schools(rows):
    """The high school lines grouped by the first digit of the ZIP code: {"0": [...], ..., "9": [...]}."""
    best, skipped = {}, 0
    for r in rows:
        name, city = expand_name(tidy(r.get("name"), 80))[:100], tidy(r.get("city"), 40)
        state, zip_ = str(r.get("state") or "").strip(), str(r.get("zip") or "").strip()
        kind = {"PUBLIC": "p", "PRIVATE": "r"}.get(r.get("type"))
        if not (name and city and kind and re.fullmatch(r"[A-Z]{2}", state) and re.fullmatch(r"\d{5}", zip_)):
            skipped += 1
            continue
        pop = r.get("population") if isinstance(r.get("population"), int) else 0
        k = key(name, city, state, zip_)
        # Two lines for the same school: keep the bigger one.
        if k not in best or pop > best[k][0]:
            best[k] = (pop, [name, city, state, zip_, kind, str(r.get("id") or "")[:20]])
    groups = {str(d): [] for d in range(10)}
    for pop, line in sorted(best.values(), key=lambda x: (-x[0], x[1][0])):
        groups[line[3][0]].append(line)
    return groups, skipped


def build_colleges(rows):
    """The college lines, biggest first."""
    best, skipped = {}, 0
    for r in rows:
        name, city = tidy(r.get("name"), 80), tidy(r.get("city"), 40)
        state = str(r.get("state") or "").strip()
        cid = re.sub(r"[^0-9A-Za-z]", "", str(r.get("id") or ""))
        if not (name and city and cid and re.fullmatch(r"[A-Z]{2}", state)):
            skipped += 1
            continue
        pop = r.get("population") if isinstance(r.get("population"), int) else 0
        alias = tidy(r.get("alias"), 80, False)
        line = [name, city, state, "", "c", "c" + cid, domain(r.get("domain"))]
        if alias and alias.lower() != name.lower():
            line.append(alias)
        k = key(name, city, state, "")
        # Two lines for the same college: keep the one with more information (a web address), then the bigger one.
        score = (1 if line[6] else 0, pop)
        if k not in best or score > best[k][0]:
            best[k] = (score, line)
    lines = sorted(best.values(), key=lambda x: (-x[0][1], -x[0][0], x[1][0]))
    return [l for s, l in lines], skipped


def dump(lines):
    """The lines as the smallest JSON text."""
    return json.dumps(lines, ensure_ascii=False, separators=(",", ":"))


def reclean():
    """Writes the names already in data/schools/z0.json ... z9.json out in full (see expand_name), keeping the order of
    the lines and the one line per name, city, state and ZIP code. Used when the original input files are not at hand."""
    changed, dropped = 0, 0
    for d in range(10):
        path = os.path.join(OUT, "z%d.json" % d)
        with open(path, encoding="utf-8") as f:
            lines = json.load(f)
        seen, out = set(), []
        for line in lines:
            new = expand_name(line[0])[:100]
            if new != line[0]:
                changed += 1
            line = [new] + line[1:]
            k = key(line[0], line[1], line[2], line[3])
            # Two lines that became the same school: keep the first one (the bigger one, since lines are sorted that way).
            if k in seen:
                dropped += 1
                continue
            seen.add(k)
            out.append(line)
        with open(path, "w", encoding="utf-8") as f:
            f.write(dump(out))
    print("names written out in full: %d, lines that became the same school and were merged: %d" % (changed, dropped))


def main():
    if "--reclean" in sys.argv:
        return reclean()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        raise SystemExit(__doc__)
    with open(args[0], encoding="utf-8") as f:
        hs_rows = json.load(f)
    with open(args[1], encoding="utf-8") as f:
        col_rows = json.load(f)
    groups, hs_skip = build_high_schools(hs_rows)
    colleges, col_skip = build_colleges(col_rows)
    n_hs = sum(len(v) for v in groups.values())
    print("high schools: %d kept, %d left out (no 5-digit ZIP, no state or no name); colleges: %d kept, %d left out"
          % (n_hs, hs_skip, len(colleges), col_skip))
    # The app relies on finding The Village School in Houston (it is the school that has its own club list).
    village = [l for l in groups["7"] if l[0] == "The Village School" and l[1] == "Houston" and l[2] == "TX"]
    problems = []
    if len(village) != 1:
        problems.append("The Village School in Houston should be there exactly once, found %d" % len(village))
    if n_hs < 30000:
        problems.append("only %d high schools: the source looks too small" % n_hs)
    if len(colleges) < 5000:
        problems.append("only %d colleges: the source looks too small" % len(colleges))
    for d, v in groups.items():
        if not v:
            problems.append("no schools with a ZIP code starting with %s" % d)
    if problems:
        print("\n".join("PROBLEM: " + p for p in problems))
        raise SystemExit(1)
    files = {"z%s.json" % d: dump(v) for d, v in groups.items()}
    files["colleges.json"] = dump(colleges)
    for name, text in files.items():
        print("%-14s %7d lines %9d bytes" % (name, len(json.loads(text)), len(text.encode("utf-8"))))
    if "--check" in sys.argv:
        return
    os.makedirs(OUT, exist_ok=True)
    for name, text in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(text)
    print("wrote %d files into data/schools/" % len(files))


if __name__ == "__main__":
    main()
