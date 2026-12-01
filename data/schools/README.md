# School lists

These files are what the quiz's school search box loads while someone types their school. They are plain data, one small file per part of the country, and nothing here is sent anywhere.

| File | What is in it |
| --- | --- |
| `z0.json` to `z9.json` | US high schools, public and private (33,760 in all: 25,806 public, 7,954 private). The number is the first digit of the school's ZIP code, so a phone only downloads the part of the country it needs (a ZIP code starting with 7 loads `z7.json`). |
| `colleges.json` | Colleges and universities (6,737). The source has no ZIP codes for them, so there is one file. It is only loaded for college students. |

About 3 MB in all. The biggest ZIP file is about 100 KB after the web server compresses it, and `colleges.json` about 165 KB.

## What a line looks like

Each file is a list of lines, and each line is a list of text pieces:

```
[name, city, state, zip, kind, id, website, alias]
```

* `kind`: `p` public school, `r` private school, `c` college.
* `zip`: five digits for a school, empty for a college.
* `id`: the government's school number (public and private) or the college's number with a `c` in front. Only the page's own `schoolvillage` quick pick uses a made-up id (`village`).
* `website`: an `https://` address, only for colleges that have one (4,372 of them). Empty for high schools: the source has none.
* `alias`: only for colleges that have one (4,264 of them), such as `UCLA`, `MIT` or `UT Austin`. The search also finds a college by it.
* Lines are sorted biggest school first, so when two schools match a search equally the bigger one is listed first.

## Where it comes from

The open GitHub project [CyberSkyline/schools](https://github.com/CyberSkyline/schools) (folder `dist/`, files `us_high_schools.json` and `us_institutions.json`, version `b009bd3`, last changed 2026-11-17). It builds the lists from the US government's own school files: the NCES public school directory (Common Core of Data) and private school survey (PSS), and the Department of Education college lists (DAPIP and College Scorecard). The school year of the government files is not stated in the project.

The project says which schools to keep: public schools that offer any of grades 9 to 12, are not closed and have at least 10 students; private schools that offer any of grades 9 to 12 and have at least 10 students. The project has no license file. What is copied here are facts that come from US government data (school names, towns, states and ZIP codes, a college's web domain and nickname), and the enrollment is only used to sort, then thrown away. The street addresses in the source are not kept.

## How it was cleaned

`tools/data/make_schools.py` reads the two source files, and:

* keeps only lines with a 5-digit ZIP code and a two-letter state (two foreign schools were dropped), and removes control characters and `<` `>`;
* tidies names (extra spaces, a lowercase "the" at the start, ALL CAPS names turned into normal capitals);
* writes the short forms in high school names out in full (added 2026-11-30: "Reedy H S" became "Reedy High School", "Acad" became "Academy"; 3,300 names changed, no two schools merged). Reason: a student types "high school", and the search only finds words that start with what was typed, so a school called "H S" was never found. The rules are in `ABBR` and `expand_name` in `make_schools.py`: whole words only, never a word joined to another with a hyphen, and a lone "Jr" is left alone because it can be part of a person's name ("Martin Luther King Jr High"). Colleges are not touched, their names already come in full;
* keeps one line when the same name, city, state and ZIP appear twice, the biggest one (163 were merged; The Village School in Houston was listed twice);
* keeps only web addresses that are a plain domain name and writes them as `https://domain`;
* stops with an error if The Village School in Houston is missing, because the app relies on finding it.

Some names are cut off at 60 letters, as in the source ("Information Technology & Software Engineering Magnet High Sc"). A few names still have short forms that were left on purpose because they could mean two things ("St" is Saint or Street, "Ed" is Education or a first name).

## Making the files again

Get the two source files (for example `git clone https://github.com/CyberSkyline/schools`, then use the two files in its `dist/` folder), then, from the repo folder:

```
python3 -I tools/data/make_schools.py path/to/us_high_schools.json path/to/us_institutions.json
```

Add `--check` to see the numbers without writing anything. Run `python3 tools/test/test_school.py` afterwards: its D1 checks look at these files.

To write the names out in full in the files that are already here, without the two source files: `python3 -I tools/data/make_schools.py --reclean` (running it twice changes nothing). It is what was done on 2026-11-30.
