#!/usr/bin/env python3
"""Builds the flyers (things the school newsletter tells students about) and puts them into the app.

Run it from the repo folder:

    python3 tools/data/make_flyers.py          # checks the entries, then writes both files
    python3 tools/data/make_flyers.py --check  # only checks them, writes nothing

What it does:
1. Reads the words from `tools/data/flyer_entries.py` (the only file to edit when a flyer is added or changes).
2. Fills in every field the app expects (ids, defaults, the activity keys) and checks the result.
3. Writes the list into `index.html` as `DATA.flyers`, between two marker comment lines (it replaces what is between
   them, so running it twice changes nothing). The first time, the block goes right after the national entries.
4. Mirrors the same list into `data/opportunities.json` as the key "flyers". Nothing else in that file is touched (the
   script first checks that it can write the file back exactly the way it found it).

It never touches the one very long DATA line or the lines of the app that use this list.
"""
import datetime
import json
import os
import re
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import flyer_entries as N  # noqa: E402

INDEX = os.path.join(ROOT, "index.html")
JSON_FILE = os.path.join(ROOT, "data", "opportunities.json")

# The two comment lines that mark the part of index.html that this script owns.
MARK_START = "// ---- The flyers: made by tools/data/make_flyers.py. Change them in tools/data/flyer_entries.py and run it again, not here. ----"
MARK_END = "// ---- End of the flyers. ----"
# The line after which the block goes the first time (the end of the national entries).
AFTER = "// ---- End of the national entries. ----"

# The order the fields are written in (the same order the other entries use, with the flyer fields at the end).
FIELDS = [
    "id", "scope", "school", "name", "type", "category", "sponsor", "sponsor_email", "contact", "description",
    "good_fit_if_you_are", "meets", "meeting_days", "meeting_time", "meeting_slots", "frequency", "location", "format",
    "paid", "transportation_needed", "time_commitment", "time_bucket", "grades", "grades_source", "status",
    "status_meaning", "how_to_join", "cost", "key_dates", "tags", "activity_types", "activity_keys", "link", "social",
    "show_in_ranked_list", "notes", "source", "when", "until", "fl",
]
# Values used when an entry does not give its own.
DEFAULT = {
    "type": "Event", "sponsor_email": "", "meeting_days": "", "meeting_time": "", "meeting_slots": [],
    "frequency": "One time", "location": "Not provided", "format": "In person", "paid": "Unpaid",
    "time_commitment": "Varies", "time_bucket": "Varies", "key_dates": "", "social": "", "show_in_ranked_list": True,
    "notes": "", "link": "", "fl": 1,
}
# Fields that must be written in every entry.
REQUIRED = ["name", "category", "sponsor", "description", "good_fit_if_you_are", "meets", "grades", "status",
            "status_meaning", "how_to_join", "cost", "tags", "activity_types", "source", "transportation_needed"]
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def build(entries):
    """Turns the short entries into full ones with an id, the defaults and the activity names and keys."""
    out = []
    for n, short in enumerate(entries, 1):
        e = dict(DEFAULT)
        e.update(N.BASE)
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
        e["id"] = "flyer-%03d" % n
        # the website name without www., for the contact line (empty when there is no link)
        e["contact"] = urlparse(e.get("link", "")).netloc.replace("www.", "")
        out.append({k: e[k] for k in FIELDS if k in e} | {k: e[k] for k in e if k not in FIELDS})
    return out


def check(entries):
    """Stops with a list of problems if an entry is missing something or breaks a rule from the notes."""
    problems = []
    ids, names = set(), set()
    for e in entries:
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
        link = str(e.get("link", ""))
        if link and (not link.startswith("https://") or " " in link):
            problems.append("%s: link must be empty or an https address without spaces" % who)
        if len(e.get("tags", [])) < 3:
            problems.append("%s: needs at least 3 tags" % who)
        if len(e.get("good_fit_if_you_are", [])) < 3:
            problems.append("%s: needs at least 3 'good fit' phrases" % who)
        if e.get("fl") != 1:
            problems.append("%s: fl must be 1" % who)
        if e.get("scope") != "School":
            problems.append("%s: flyers are for the School tab (scope School)" % who)
        # dates: a real calendar date, and the day it matters is not after the last day it is shown
        for k in ("when", "until"):
            v = e.get(k)
            if v is None:
                continue
            try:
                if not DATE.match(v):
                    raise ValueError
                datetime.date.fromisoformat(v)
            except ValueError:
                problems.append("%s: %s must be a real date like 2026-12-10" % (who, k))
        if e.get("when") and e.get("until") and e["when"] > e["until"]:
            problems.append("%s: when is after until" % who)
        if e.get("when") and not e.get("until"):
            problems.append("%s: has a date (when) but no until, so it would never go away" % who)
        text = json.dumps(e, ensure_ascii=False)
        # no money amounts, no email addresses, no web address in the text (links go in the link field only)
        if "$" in text:
            problems.append("%s: has a dollar sign (leave amounts out)" % who)
        if re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text):
            problems.append("%s: has an email address (do not publish staff or student emails)" % who)
        # a web address belongs in the link field only (form and QR code links from the newsletter are left out on purpose)
        if re.search(r"https?://|www\.", json.dumps({k: v for k, v in e.items() if k != "link"}, ensure_ascii=False)):
            problems.append("%s: has a web address in the text (put a link in the link field only)" % who)
        # only plain letters plus the curly apostrophe, so nothing odd reaches the page
        odd = sorted({c for c in text if ord(c) > 126 and c != "\u2019"})
        if odd:
            problems.append("%s: has unusual characters %s" % (who, odd))
        if "<" in text:
            problems.append("%s: has a < sign" % who)
    if problems:
        print("\n".join("PROBLEM: " + p for p in problems))
        raise SystemExit(1)


def js(e):
    """One entry as a line of JavaScript (JSON is valid JavaScript), safe to place inside a script tag."""
    s = json.dumps(e, ensure_ascii=False, separators=(",", ":"))
    return s.replace("<", "\\u003c").replace(">", "\\u003e").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def block(flyers):
    """The lines that go into index.html."""
    lines = [MARK_START]
    lines.append("// DATA.flyers: things the school newsletter tells students about (competitions, events, programs). They show on the School tab, under Happening soon, for people at The Village School only. fl:1 keeps them out of the club list and out of its scores, and until (a date) hides each one after its last day.")
    lines.append("DATA.flyers=[")
    for e in flyers:
        lines.append("// " + e["name"])
        lines.append(js(e) + ",")
    lines.append("];")
    lines.append(MARK_END)
    return lines


def write_index(flyers):
    """Puts the block into index.html: replaces the part between the markers, or inserts it after the national entries."""
    with open(INDEX, encoding="utf-8") as f:
        text = f.read()
    lines = text.split("\n")
    new = block(flyers)
    if MARK_START in lines:
        a, b = lines.index(MARK_START), lines.index(MARK_END)
        lines[a:b + 1] = new
    else:
        i = lines.index(AFTER)
        lines[i + 1:i + 1] = new
    with open(INDEX, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def write_json(flyers):
    """Adds the key flyers (after orgs) to data/opportunities.json and leaves the rest exactly as it was."""
    with open(JSON_FILE, encoding="utf-8") as f:
        raw = f.read()
    data = json.loads(raw)
    if json.dumps(data, indent=2, ensure_ascii=False) != raw:
        raise SystemExit("data/opportunities.json is not in the plain format this script can write back; not changed")
    out = {}
    for k, v in data.items():
        if k == "flyers":
            continue
        out[k] = v
        if k == "orgs":
            out["flyers"] = flyers
    if "orgs" not in data:
        out["flyers"] = flyers
    with open(JSON_FILE, "w", encoding="utf-8") as f:
        f.write(json.dumps(out, indent=2, ensure_ascii=False))


def main():
    flyers = build(N.FLYERS)
    check(flyers)
    print("%d flyers look fine" % len(flyers))
    if "--check" in sys.argv:
        return
    write_index(flyers)
    write_json(flyers)
    print("wrote index.html and data/opportunities.json")


if __name__ == "__main__":
    main()
