"""The flyers: things the school's weekly newsletter tells students about, for Bulletin (the text of every entry).

This file is only the words. `make_flyers.py` reads it, checks it and writes it into `index.html` (as DATA.flyers) and
into `data/opportunities.json` (as the key "flyers").

Why these exist (2026-11-30): the owner showed that the school's club spreadsheet is not complete and not up to date,
because new flyers come out every week (in the VHS Student Newsletter) for things that are not in it. Bulletin keeps
them in one place, with the date, and takes each one off by itself when its last day has passed.

Where the facts come from: screenshots of the VHS Student Newsletter for the week of November 30 to December 4, 2026,
which the owner sent on 2026-11-30 (the flyers and the text around them). The descriptions are written in my own words.
Left out on purpose: staff and student email addresses, the MobileServe class codes (they are in the newsletter, but
they are not for a public page), the QR code and form links, and money amounts.

Fields that only flyers have:
- `when`: the date that matters most, as YYYY-MM-DD (the day of an event, or the deadline). The page uses it to sort
  "Happening soon" with the nearest first. An entry with no `when` is ongoing and goes after the dated ones.
- `until`: the last day it is still worth showing, as YYYY-MM-DD. After that day the page hides it everywhere (the list,
  Home, Search, My Activities). An entry with no `until` never expires, so use one for anything with an end.
- `fl`: 1 on every entry. It keeps flyers out of the School club list and out of its match scores (they are scored
  against the same scale as the clubs, but they never change a club's score).

Every entry is for The Village School only (scope "School"). To add a flyer: add an entry here, run
`python3 tools/data/make_flyers.py`, run the tests, and push. To take one off early, delete it here and run it again.
"""

# The activity names the quiz offers (WANT in index.html), by a short word, so the entries below stay short.
ACT = {
    "club": "Join a club",
    "volunteer": "Volunteer or do service projects",
    "research": "Research",
    "compete": "Compete (debate, robotics, case competitions)",
    "lead": "Lead or organize events",
    "perform": "Perform or create (music, theater, art)",
}
# The short key the app stores next to each activity name (activity_keys in the data).
KEY = {
    "club": "club", "volunteer": "volunteer", "research": "research", "compete": "compete", "lead": "lead",
    "perform": "perform_create",
}

# What every flyer has unless it says otherwise.
BASE = {
    "scope": "School",
    "school": "The Village School",
    "transportation_needed": "No (on campus)",
    "grades": "9-12",
    "grades_source": "school newsletter",
    "source": "VHS Student Newsletter, week of November 30 to December 4, 2026",
}

FLYERS = [
    # 1. The one with a deadline: a competition for performers.
    {
        "name": "Nord Anglia’s Global Stage (NAGS) competition",
        "type": "Competition",
        "category": "Performing Arts",
        "sponsor": "The Village School (Nord Anglia)",
        "description": "A Nord Anglia school competition for performers. Enter in vocal music, instrumental music, dance, or speech and drama, alone or as a group. Winners from The Village School go on to the global competition.",
        "good_fit": ["musical", "likes to perform", "a dancer or actor", "confident on stage", "creative"],
        "meets": "Entries are due January 15, 2027",
        "location": "Entry is through the school (details are on Global Campus)",
        "format": "Varies",
        "frequency": "Once a year",
        "time_commitment": "Varies",
        "status": "Open: entries are due January 15",
        "status_meaning": "You can enter now. The flyer says all ages can enter.",
        "how_to_join": "Read the rules and fill in the entry form on Global Campus (the school’s learning site), or ask the teacher named on the flyer. Solo and group entries are both fine.",
        "cost": "Not provided",
        "key_dates": "Entries are due January 15, 2027. Winners go on to the global competition.",
        "when": "2027-01-15",
        "until": "2027-01-15",
        "tags": ["music", "vocal", "instrumental", "dance", "speech", "drama", "theater", "performing", "talent", "competition"],
        "act": ["compete", "perform"],
        "link": "",
        "notes": "Seen in the school newsletter, as a flyer and in the text next to it. The rules are on Global Campus.",
    },
    # 2. The one with a date this month: a study experiment with free pizza.
    {
        "name": "The Focus Factory",
        "type": "Event",
        "category": "Music & Science",
        "sponsor": "The Village Music Lab",
        "description": "A 30-minute study experiment. You study to a sound chosen for you (no music, alpha, beta or gamma waves), then take quick tests of focus and memory to see how the sounds affect you. Free pizza if you finish it.",
        "good_fit": ["curious about science", "likes experiments", "has midterms coming up", "likes free food"],
        "meets": "Thursday, December 10, 3:30 to 4:00 PM",
        "location": "The Band Room",
        "frequency": "One time",
        "time_commitment": "30 min, one time",
        "time_bucket": "Under 1 hr/wk",
        "status": "Open: sign up before December 10",
        "status_meaning": "You can sign up now.",
        "how_to_join": "Scan the QR code on the flyer to sign up, or ask the Music Lab.",
        "cost": "Free",
        "key_dates": "Thursday, December 10, 3:30 to 4:00 PM, in the Band Room",
        "when": "2026-12-10",
        "until": "2026-12-10",
        "tags": ["study", "focus", "music", "science", "psychology", "neuroscience", "experiment", "memory", "pizza", "midterms"],
        "act": ["research"],
        "link": "",
        "notes": "A good way to study with friends before midterms. It also comes with free snacks.",
    },
    # 3. Ongoing: how to earn and log service hours at school.
    {
        "name": "Viking Outreach (community service at VHS)",
        "type": "Service program",
        "category": "Service",
        "sponsor": "The Village School",
        "description": "The school’s community service program. Volunteer with a nonprofit, help at a community event, join a cleanup, tutor or coach younger students, or serve through a school club, then log your hours on the MobileServe app or website.",
        "good_fit": ["service-minded", "needs service hours", "likes helping others", "organized"],
        "meets": "Ongoing: log hours any time",
        "location": "On campus and around the community",
        "frequency": "Ongoing",
        "time_commitment": "Varies",
        "status": "Open to all students",
        "status_meaning": "Every student can log service hours.",
        "how_to_join": "Log your hours on the MobileServe app or at MobileServe.com. Your class code is in the school newsletter.",
        "cost": "Free",
        "key_dates": "Graduation needs 40 service hours for the classes of 2027 and 2028, 60 for 2029 and 80 for 2030.",
        "tags": ["service hours", "volunteering", "community service", "graduation requirement", "nonprofit", "cleanup", "tutoring", "mentoring", "MobileServe"],
        "act": ["volunteer"],
        "link": "https://mobileserve.com",
        "notes": "Does not count: paid work or internships, personal chores, donations without volunteer time, activities mostly for your own benefit (like training or paid lessons), or service that does not follow VHS guidelines.",
    },
    # 4. Ongoing: start your own event, fundraiser or drive.
    {
        "name": "Propose a campus event, fundraiser or drive",
        "type": "Student-led project",
        "category": "Leadership",
        "sponsor": "The Village School",
        "description": "Have an idea for campus? Students can propose events, fundraisers and donation drives, and personal projects are welcome. Ask a teacher or staff member to supervise first, send the form in early, and wait for written approval before you advertise or collect anything.",
        "good_fit": ["a leader", "organized", "has an idea to try", "likes planning events", "wants to start something"],
        "meets": "Activities can run from October 1 to May 1",
        "location": "On campus",
        "frequency": "Whenever you have an idea",
        "time_commitment": "Varies",
        "status": "Open: forms are reviewed, approval is not guaranteed",
        "status_meaning": "Anyone can send in a proposal. The school reviews every one.",
        "how_to_join": "Fill in the school’s event, donation or fundraiser form (linked in the newsletter) at least 2 weeks before your start date, with a faculty or staff supervisor who agreed first.",
        "cost": "Free",
        "key_dates": "Send the form at least 2 weeks before you start. Activities can take place from October 1 to May 1.",
        "until": "2027-05-01",
        "tags": ["leadership", "event planning", "fundraiser", "donation drive", "organizing", "student-led", "initiative", "service"],
        "act": ["lead", "volunteer"],
        "link": "",
        "notes": "Calendar space is limited and organizations come first. Do not advertise, collect money or donations, or start before you have written approval.",
    },
    # 5. Already over: kept so the page can show that ended flyers disappear by themselves (the page hides it from November 27).
    {
        "name": "Tech Drive (donate your old tech)",
        "type": "Drive",
        "category": "Service",
        "sponsor": "CSHS",
        "description": "A drive to donate old tech. Students who dropped off a device earned 1 service hour. Drop-off was at the front desk and in room D200.",
        "good_fit": ["service-minded", "has old tech to give", "needs service hours"],
        "meets": "October 26 to November 26",
        "location": "The front desk and room D200",
        "frequency": "One time",
        "time_commitment": "A few minutes",
        "status": "Ended on November 26",
        "status_meaning": "This drive is over.",
        "how_to_join": "It has ended.",
        "cost": "Free",
        "key_dates": "October 26 to November 26",
        "when": "2026-11-26",
        "until": "2026-11-26",
        "tags": ["tech", "donation drive", "service hours", "recycling", "electronics", "service"],
        "act": ["volunteer"],
        "link": "",
        "notes": "Still shown in the school newsletter three days after it ended (on November 29).",
    },
]
