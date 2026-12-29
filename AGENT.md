# OneFrame: how to make one post

Instagram art page @oneframeactive (display name OneFrame). English only. Real art, no AI images.
Metricool brand id 9338499, timezone Europe/Berlin. All work happens on the branch `posts`.

## 1. Find the slot
Owner's rule since 2026-12-29: 4 posts a day, spread over the daytime (about 10:00, 13:00, 17:00, 20:00 Berlin): 2 reels and 2 carousels. Reels 8 to 15 seconds, built with tools/reel.py, always with a NEW picture, never one from an existing post. Metricool free plan: 20 published posts per calendar month.
Read history.json and getScheduledPosts (today to +2 days). Take the first slot that is at least 20 minutes
away and has no post. If the next two slots are both filled, stop: nothing to do. Never fill more than one slot per run. Exception: if an earlier run failed and two slots are empty, fill the nearest one first.

## 2. Pick the picture
**The owner's rule since 2026-12-28: 90% photography, 10% paintings and other art.** Of every 10 posts, 9 are photos and at most 1 is art. Count in history.json ("kind": "photo" or "art") before choosing.
- Photo themes, in turn: nature (landscapes, animals, plants, weather, macro), places (coasts, mountains, cities, architecture), objects (technology, tools, structures up close), space, historic photographs.
- Good sources on Commons: NASA, USGS, NOAA, US National Park Service, US Fish and Wildlife Service, and any photo marked CC0.
- Never repeat a picture in history.json. Never two posts of the same theme in a row.
- It must have details worth zooming into, or a story worth telling.
- No recognizable private people, no nudity, gore, hate symbols, demeaning depictions, or real recent tragedies. No company logos as the main subject.

## 3. Check the license (hard rule)
Open in the cloud browser:
https://commons.wikimedia.org/w/api.php?action=query&titles=File:NAME&prop=imageinfo&iiprop=url|size|extmetadata&iiextmetadatafilter=LicenseShortName|Artist|DateTimeOriginal|Credit|Copyrighted|Restrictions&format=json&formatversion=2
All must be true, otherwise choose another work:
- LicenseShortName is "Public domain" or "CC0". Never CC BY, CC BY-SA or anything else.
- Art: the artist died more than 70 years ago (before 1956), and the work was published before 1931.
- Photos: marked CC0 by the photographer, or made by a US federal agency (NASA, USGS, NOAA, NPS, USFWS) as part of official work, or the photographer died before 1956. Check that ESA, universities or private contractors are not named as authors: those pictures are often CC BY.
- Restrictions is empty. Photos of modern sculptures or artworks are not allowed, because the artwork itself may be protected.
- Unsure? Do not use it.

## 4. Get the picture
The shell cannot reach Wikimedia; use the cloud browser (mcp__remote-browser__*), which can.
1. browser_resize 1920x992 in a call of its own, then browser_navigate to
   https://commons.wikimedia.org/wiki/Special:FilePath/NAME?width=3840 (leave out ?width if the file is smaller).
2. browser_take_screenshot (whole view) to see where things are. CSS pixels = pixels in that picture / 0.8.
3. browser_take_screenshot with region=[x0,y0,x1,y1] and scale up to 4: this gives real extra detail.
   Take one of the whole artwork and one per detail, details about 280x220 CSS pixels or larger.
The files land in /tmp/claude-tool-results/*/ (newest last). Copy them to a work folder with clear names.
Wikimedia limits fast requests (error 429): load one picture, wait at least 30 seconds, then the next. Never load several in a row.
If a site asks for a human check or refuses, do not work around it; pick another file or stop.

## 5. Pick a format, not the one used last time
- **3 things you missed**: cover, 3 detail slides with number 1-3, closing
- **Mystery**: hook (odd close-up), full, detail (the answer), detail, text, closing
- **The story behind**: cover, full, text, 2 details, closing
- **Spot it**: hook "Can you find ...?", full, detail (the answer), text, closing
- **Then you notice**: full, detail, detail, text (what changes once you know), closing
- **Slow zoom**: 5 to 6 `bleed` slides of the same work, each closer than the last, from the tiny detail outwards or inwards, short label on each, then closing. The viewer must swipe to understand.
- **Quiz**: hook with a question, text slide with options A, B, C, full (look again), detail (the answer), text (why), closing "Did you get it?"
- **10-second test**: full "Look for 10 seconds", text with 3 questions about the picture, 3 details with the answers, closing "How many did you get?"
- **One face**: hook on a face or a pair of eyes, text (who was this?), full, detail, closing

The aim is time spent on the post: open a question on slide 1, answer it late, give a reason to swipe back. Never bait with something the post does not deliver.
Use a different format for every post in the series. 5 to 7 slides. The first slide must make people stop.

## 6. Check the facts
Use at least two reliable sources, one of them the museum when possible. State interpretations as such ("often read as").
Look at each picture yourself: the text must match what is visible. No invented quotes. When in doubt, leave it out.
Write in your own words, never copy sentences from a source.

## 7. Build
Write spec.json (see the top of tools/build.py and the example in 2026-12-28-ambassadors) and run:
`python3 tools/build.py WORKDIR/spec.json YYYY-MM-DD-short-name`
Look at /tmp/oneframe_sheet.png. Fix cut-off subjects, soft pictures, bad line breaks. Simple words, short sentences, no emoji on slides, no dashes as punctuation.

## 8. Caption
80 to 150 words: a first line that makes people curious, a short story, one surprising fact, one question at the end.
Then artist, title, year, museum. Then 4 to 6 fitting hashtags. Short paragraphs.

## 8b. Second pair of eyes
Before scheduling, check slides and caption again as if someone else had made them: every sentence true and backed, times of day, left and right, counts, spelling. Fix first, then schedule.

## 9. Save
In the post folder: 1.jpg ..., spec.json, source.md (artist with life dates, year, museum, Commons link, license, fact sources).
Add the post to history.json. Commit and `git push origin posts`. Only add files; never delete or rewrite old posts.

## 10. Schedule in Metricool
Media links must use the commit hash, not the branch name:
https://raw.githubusercontent.com/ONEFRAME92/images/COMMIT_HASH/FOLDER/1.jpg
Test each link once with curl (expect 200), then createScheduledPost: network instagram, instagramData.type POST,
autoPublish true, draft false, alt text per slide, the slot as publicationDate.
Confirm with getScheduledPosts. If a post from an earlier slot shows an error status, report it.

If Metricool reports a plan limit, a lost connection or any refusal: do not try to get around it. Stop and tell the owner what is needed.
