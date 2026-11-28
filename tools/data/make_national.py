#!/usr/bin/env python3
"""Builds the national school clubs and national volunteering groups and puts them into the app.

Run it from the repo folder:

    python3 tools/data/make_national.py          # checks the entries, then writes both files
    python3 tools/data/make_national.py --check  # only checks them, writes nothing

What it does:
1. Reads the words from `tools/data/national_entries.py` (the only file to edit when an entry changes).
2. Fills in every field the app expects (ids, defaults, the activity keys) and checks the result.
3. Writes the two lists into `index.html` as `DATA.chapters` and `DATA.orgs`, between two marker comment lines (it
   replaces what is between them, so running it twice changes nothing).
4. Mirrors the same two lists into `data/opportunities.json` as the keys "chapters" and "orgs". Nothing else in that
   file is touched (the script first checks that it can write the file back exactly the way it found it).

It never touches the one very long DATA line or the lines of the app that use these lists.
"""
import json
import os
import re
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import national_entries as N  # noqa: E402

INDEX = os.path.join(ROOT, "index.html")
JSON_FILE = os.path.join(ROOT, "data", "opportunities.json")

# The two comment lines that mark the part of index.html that this script owns.
MARK_START = "// ---- The national entries: made by tools/data/make_national.py. Change them in tools/data/national_entries.py and run it again, not here. ----"
MARK_END = "// ---- End of the national entries. ----"

# The order the fields are written in (the same order the older entries use, with nat at the end).
FIELDS = [
    "id", "scope", "school", "name", "type", "category", "sponsor", "sponsor_email", "contact", "description",
    "good_fit_if_you_are", "meets", "meeting_days", "meeting_time", "meeting_slots", "frequency", "location", "format",
    "paid", "transportation_needed", "time_commitment", "time_bucket", "grades", "grades_source", "status",
    "status_meaning", "how_to_join", "cost", "key_dates", "tags", "activity_types", "activity_keys", "link", "social",
    "show_in_ranked_list", "notes", "source", "nat",
]
# Values used when an entry does not give its own.
DEFAULT = {
    "school": "", "type": "Club", "sponsor_email": "", "meets": "Varies", "meeting_days": "", "meeting_time": "",
    "meeting_slots": [], "frequency": "", "location": "Varies", "format": "In person", "paid": "Unpaid",
    "time_commitment": "Varies", "time_bucket": "Varies", "grades_source": "national organization website",
    "key_dates": "", "social": "", "show_in_ranked_list": True, "notes": "", "nat": 1,
}
# Fields that must be written in every entry.
REQUIRED = ["name", "category", "sponsor", "description", "good_fit_if_you_are", "grades", "status", "status_meaning",
            "how_to_join", "cost", "tags", "activity_types", "link", "source", "transportation_needed"]


def build(entries, base, prefix):
    """Turns the short entries into full ones with an id, the defaults and the activity names and keys."""
    out = []
    for n, short in enumerate(entries, 1):
        e = dict(DEFAULT)
        e.update(base)
        e.update(short)
        # good_fit -> good_fit_if_you_are, act -> activity_types and activity_keys
        if "good_fit" in e:
            e["good_fit_if_you_are"] = e.pop("good_fit")
        acts = e.pop("act", [])
        bad = [a for a in acts if a not in N.ACT]
        if bad:
            raise SystemExit("%s: unknown activity %s" % (e.get("name"), bad))
        e["activity_types"] = [N.ACT[a] for a in acts]
        e["activity_keys"] = [N.KEY[a] for a in acts]
        e["id"] = "%s-%03d" % (prefix, n)
        # the website name without www., for the contact line
        e["contact"] = urlparse(e.get("link", "")).netloc.replace("www.", "")
        out.append({k: e[k] for k in FIELDS if k in e} | {k: e[k] for k in e if k not in FIELDS})
    return out


def first_sentence(t):
    """The first sentence of a description, cut the way the app cuts it."""
    return re.split(r"[.!?]\s", t)[0].rstrip(".")


def check(all_entries):
    """Stops with a list of problems if an entry is missing something or breaks a rule from the notes."""
    problems = []
    ids, names = set(), set()
    for e in all_entries:
        who = e.get("name", "?")
        for k in REQUIRED:
            if not e.get(k):
                problems.append("%s: %s is empty" % (who, k))
        if e["id"] in ids:
            problems.append("%s: duplicate id" % who)
        ids.add(e["id"])
        if who in names:
            problems.append("%s: duplicate name" % who)
        names.add(who)
        if not str(e.get("link", "")).startswith("https://") or " " in e.get("link", ""):
            problems.append("%s: link must be an https address without spaces" % who)
        if len(e.get("tags", [])) < 3:
            problems.append("%s: needs at least 3 tags" % who)
        if len(e.get("good_fit_if_you_are", [])) < 3:
            problems.append("%s: needs at least 3 'good fit' phrases" % who)
        if e.get("nat") != 1:
            problems.append("%s: nat must be 1" % who)
        text = json.dumps(e, ensure_ascii=False)
        # no money amounts and no years (they go out of date)
        if "$" in text:
            problems.append("%s: has a dollar sign (leave amounts out)" % who)
        if re.search(r"\b(19|20)\d\d\b", text):
            problems.append("%s: has a year (leave dates out)" % who)
        # only plain letters plus the curly apostrophe, so nothing odd reaches the page
        odd = sorted({c for c in text if ord(c) > 126 and c != "\u2019"})
        if odd:
            problems.append("%s: has unusual characters %s" % (who, odd))
        if "</" in text or "<" in text:
            problems.append("%s: has a < sign" % who)
        # a long first sentence is cut with ... on the card; say so (not an error)
        fs = first_sentence(e.get("description", ""))
        if len(fs) > 84:
            print("note: %s: first sentence is %d characters, so the card cuts it" % (who, len(fs)))
    if problems:
        print("\n".join("PROBLEM: " + p for p in problems))
        raise SystemExit(1)


def js(e):
    """One entry as a line of JavaScript (JSON is valid JavaScript), safe to place inside a script tag."""
    s = json.dumps(e, ensure_ascii=False, separators=(",", ":"))
    return s.replace("<", "\\u003c").replace(">", "\\u003e").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def block(chapters, orgs):
    """The lines that go into index.html."""
    lines = [MARK_START]
    lines.append("// DATA.chapters: national clubs, honor societies and teams that many US high schools have a chapter of. They show on the School tab for people whose school is not The Village School (nat:1 keeps them out of the Village list and its scores).")
    lines.append("DATA.chapters=[")
    for e in chapters:
        lines.append("// " + e["name"])
        lines.append(js(e) + ",")
    lines.append("];")
    lines.append("// DATA.orgs: national volunteering groups and teen programs with local branches. They show on the Community tab for people who live outside the Houston area (nat:1 keeps them out of the Houston list and its scores).")
    lines.append("DATA.orgs=[")
    for e in orgs:
        lines.append("// " + e["name"])
        lines.append(js(e) + ",")
    lines.append("];")
    lines.append(MARK_END)
    return lines


def write_index(chapters, orgs):
    """Puts the block into index.html: replaces the part between the markers, or inserts it after the DATA line."""
    with open(INDEX, encoding="utf-8") as f:
        text = f.read()
    lines = text.split("\n")
    new = block(chapters, orgs)
    if MARK_START in lines:
        a, b = lines.index(MARK_START), lines.index(MARK_END)
        lines[a:b + 1] = new
    else:
        i = next(n for n, l in enumerate(lines) if l.startswith("const BRAND="))
        lines[i + 1:i + 1] = new
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def write_json(chapters, orgs):
    """Adds the keys chapters and orgs (after explore) to data/opportunities.json and leaves the rest exactly as it was."""
    with open(JSON_FILE, encoding="utf-8") as f:
        raw = f.read()
    data = json.loads(raw)
    if json.dumps(data, indent=2, ensure_ascii=False) != raw:
        raise SystemExit("data/opportunities.json is not in the plain format this script can write back; not changed")
    out = {}
    for k, v in data.items():
        if k in ("chapters", "orgs"):
            continue
        out[k] = v
        if k == "explore":
            out["chapters"] = chapters
            out["orgs"] = orgs
    if "explore" not in data:
        out["chapters"], out["orgs"] = chapters, orgs
    with open(JSON_FILE, "w", encoding="utf-8") as f:
        f.write(json.dumps(out, indent=2, ensure_ascii=False))


def main():
    chapters = build(N.CHAPTERS, N.CHAPTER_BASE, "chapter")
    orgs = build(N.ORGS, N.ORG_BASE, "org")
    check(chapters + orgs)
    print("%d school entries and %d community entries look fine" % (len(chapters), len(orgs)))
    if "--check" in sys.argv:
        return
    write_index(chapters, orgs)
    write_json(chapters, orgs)
    print("wrote index.html and data/opportunities.json")


if __name__ == "__main__":
    main()
