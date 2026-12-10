# The Ohio State University (osu), stage 0: charter and config

Date 2026-12-09. Branch `agent/osu-onboard` (not landed). Status stays `onboarding`. Scope: D-0135 (refining D-0099/D-0103). Task OSU-S0-1209.

## Ids (local OpenAlex snapshot only; no API calls; ROR relationships not queried live)
- Primary I52357470 (ROR 00rs6vg23), first in `ids.openalex`.
- In scope, lineage children: regional campuses Mansfield I2800773976, Marion I2801551205, Lima I2801706460, Newark I4210107394 (same legal university, not ranked separately by GRAS); Byrd Polar and Climate Research Center I4400009048 and CHRR I4405258085 (OSU research centres, OSU the only parent). Wooster/ATI has no OpenAlex id (carried by I52357470 or raw string).
- Excluded lineage children (joint entities): Center for Muscle Health and Neuromuscular Disorders I4210094986 (jointly under Nationwide Children's Hospital), NSF National eXtreme Ultrafast Science Facility I4405254524 (national facility, NSF co-parent). Both are children; no parent excluded; no other atlas school's id excluded.
- Related, regex-only (OSU-owned): Wexner Medical Center I2802841970, Ohio State University Hospital I4210109577, Arthur G. James Cancer Hospital / Solove Research Institute I2799885155.
- Unlisted: University System of Ohio I2802096936 (system parent, never excluded), Nationwide Children's Hospital I1314135232 (independent), Ohio Supercomputer Center I34077533 (separate state entity), Ohio State Office of the Governor I4210111383 (not OSU).

## Computing units
- CSE (Computer Science and Engineering): full. ECE and Statistics: affiliated. Integrated Systems Engineering and TDAI: not charter units (see questions). OSC: out.
- Listing URLs (cse.osu.edu/people/faculty, ece.osu.edu/people/faculty, stat.osu.edu/people) are best guesses, NOT verified; stage 1 settles them.

## Checks
- `school_config.py --check osu`: ok (24 must_match, 27 must_not_match; Ohio University, Oklahoma State, Oregon State, Ohio Northern, Kent State, Wright State, Columbus State and the matching person@ addresses refused).
- `school_hosts.py osu`: 5 hosts, 0 inconsistent: live 2 (stat.osu.edu, kb.osu.edu [Crawl-delay 10]), none 3 (cse.osu.edu and ece.osu.edu: robots name AI agents with a disallow; etd.ohiolink.edu: robots disallow). Thesis: OhioLINK ETD disallowed, Knowledge Bank allowed; no adapter at stage 0.
- `dblp_affiliated.py osu --pubs` (local dump 2026-09-01): 443 persons (396 by note, 37 note+url, 10 url only). Of the 107 distinct affiliation strings the regex matches, every one names Ohio State; none names another OSU.
- Gate 0: see the commit message / coordinator re-run (snapshot merge 32802514).

## Owner questions
1. cse.osu.edu and ece.osu.edu disallow AI agents (use none, live and Wayback), so CSE has no readable roster host: stage 1 needs an alternative (e.g. an official OSU publication or the college site if its robots allow). Recommend: look for a bulletin/catalogue or engineering.osu.edu source at stage 1; do not read the blocked hosts.
2. Statistics affiliated; ISE and TDAI left out (ISE is operations/industrial engineering; TDAI is a cross-college institute whose faculty sit in home departments). Recommend: keep as is.
3. Regional campuses admitted as the same legal university (D-0103 precedent). Confirm.
4. Byrd Polar and CHRR are in lineage as OSU centres; NSF NEXUS and the Muscle Health centre excluded as joint. Confirm.
