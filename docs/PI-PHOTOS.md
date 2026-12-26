# Stage 13: PI photos

Owner request, 2026-12-25: for each lab at each university, collect a picture of the PI and show it on the lab in the atlas.

Stage 13 runs beside the other stages, like Stage 11. (Stage 12 is the AI-disclosure review.) It needs `pis.json` and the Stage 3 website record, changes no other stage's gate or score, and is judged per PI.

## Running it

```sh
atlas pi-photos collect <school>                    # propose one photo per PI from the pages Stage 3 stored
atlas pi-photos sheet <school> --out <dir>          # numbered contact sheets and sheet.json
atlas pi-photos record <school> REVIEW.json         # accept / reject / opt_out
atlas pi-photos collect <school>                    # after rejections: the next candidate
atlas pi-photos collect <school> --wayback          # images gone from the live web
atlas submit --array=0-<n-1>%8 tools/pi-photos.slurm <school> ...   # many schools
atlas stage-gate <school> 13 --record
```

`collect` skips PIs that already have a result. `--retry` asks again with fresh requests. Do not run it for a school while another job is fetching that school's pages.

## What ties a photo to a PI

Identity comes from the page, never from comparing faces. In order of strength:

| Basis | Where it counts |
| --- | --- |
| the PI's full name in the alt text, title or caption | any recorded page, including the department listing |
| the full name in the file name | any recorded page except as noted below |
| the surname, in the text or file name | the PI's own page, school profile or lab site |
| the first name, or a word such as "headshot" or "me" | the PI's own page or school profile only |
| the first content image of the page, with nothing else to go on | the PI's own homepage or school profile |

An image whose text or file name gives another PI of the school is never proposed. Neither is a logo, banner or placeholder, an image under 80 px, or one shaped like a banner.

## Review

Every proposal is reviewed before it can be exported. Open the contact sheet beside `sheet.json`, and accept a photo only when both hold:

1. it is a portrait of one person: no group, logo, building, drawing or placeholder;
2. the recorded tie (`why`, `text`, `url`, `page`) supports this PI. For the two weakest bases, open the page.

`REVIEW.json` is a list of `{pi, sha256, decision, reviewer, note}`. A decision binds to the exact image bytes, and a rejection needs a note.

## Outcomes

| Outcome | Gate |
| --- | --- |
| `accepted`, `no_photo_on_checked_pages`, `opted_out` | closed |
| `proposed`, `rejected`, `fetch_failed`, `no_stored_page`, `robots_or_host_refusal`, `not_collected` | open |

The gate passes when every PI is closed. `no_photo_on_checked_pages` describes the pages listed in the record; it does not claim that no photo exists.

## On the site

The owner asked (2026-12-25) for the face inside the PI's yellow circle on the lab map. The circle is drawn at once; the photo fades in when it loads, inside a yellow ring, and the circle stays yellow when there is no photo. The PI's detail panel links to the page the photo came from.

```sh
atlas pi-photos export <school> [...] --display thumbnail --out <dir> --hierarchy <site>/atlas/data/cs-hierarchy
python3 <site>/scripts/install-pi-photos.py <dir>      # replaces atlas/data/pi-photos and updates data.json
```

Export every published school in one call: the install replaces the whole folder, so withdrawn photos leave the site.

## Fetching, storage and rights

- Requests go through `tools/school_web.py`: robots.txt, per-host delays, and no return to a host that refused. Redirects are followed only within the same site.
- Images, results and decisions are in `stores/<school>/pi-photos.sqlite`, which is not in git. Reports are `reports/pi-photos.json` and `reports/STAGE-13.md`.
- Photos on faculty pages rarely state a licence, so each record says `licence: not_stated`. `atlas pi-photos export` therefore requires an explicit `--display`:
  - `link` writes only the source page, with no image;
  - `thumbnail` also writes a 320 px copy for the site to serve, credited and linked to its source page. The owner approved this for the site on 2026-12-25, with the source link and removal on request. Papers stay under D-0012.
- **Removal:** when a PI asks, record `opt_out`. The stored bytes are deleted, and later collections and exports skip that person.

## Selection rules added after the first schools were reviewed

- An image whose text names another PI of the school is never proposed, even when it also names this PI (group strips and event photos).
- A long, news-like caption ranks below any plain portrait.
- When the image link on a stored page is gone (404 or 410), the PI's own page is read once more, live, and its current links are tried. A 403 is a refusal and is not retried.
- An image rejected with a note that starts with `placeholder` is refused for every PI of that school.
- When nothing usable is on the stored pages, the page that a department listing or the lab site links under the PI's full name is opened (same site, or a homepage a listing links; two different links for one name = none). Listings served as JSON are read too.
- A PI for whom only a listing could be read stays open (`no_stored_page`): a listing alone never proves that there is no photo.
- The first content image of the PI's own school profile may be proposed as a weak tie. An unnamed picture that is also shown for a colleague is refused.
- Initials are not a first name ("CHAN, C H" fits every Chan of a department). A PI whose own name is only initials keeps them when no colleague has the same last name. The part before a comma is the last name: "CHAN, Katie K H" never fits "CHAN, Rosa H M".
- Images that a page's script draws count with the name the script gives them: staff lists written as data (Beihang) and the faculty-homepage system of many Chinese universities (`addimg`). Two people of one name with two pictures: neither counts.
- A lab site whose address carries the PI's name and no word for a group (`ylmao.github.io`) is read as their own homepage.
- Counters, trackers and page furniture never count as the first image. 头像, 照片 and 证件照 are portrait words, not names. On a school profile, an alt text that only repeats the file name is ignored.
- A file name counts as the full name only when both parts stand as words or are run together. A part found inside another name does not count (`zhangjingzhao.jpg` is not Zhao Hang).
- Archive lookups share one request every 6 seconds with every other session. Collect the live sites first, then run `collect <school> --wayback --gone` with `WAYBACK_LOW=1`, a few schools at a time.
