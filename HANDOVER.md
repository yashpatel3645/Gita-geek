# Gita Geek handover (read this first in a new chat)

Hindi Bhagavad Gita shorts for YouTube, Instagram and Facebook. The owner works from a phone and is not technical.

## How it runs (GitHub Actions on this repo)
- `make-video.yml` (input `episode`, e.g. day05) renders `content/<episode>.json`; the video is pushed to branch `preview` as `<episode>.mp4`.
- `post-video.yml` posts it: inputs `run_id` (of the make run), `episode`, `youtube`, `instagram`, `facebook`, `instagram_story`, `facebook_story`, `youtube_private`.
- `make-art.yml` creates any missing scene listed in `gen_art.py` (paid, about 3p each). Ask the owner before generating more.
- Keys are in GitHub repository secrets. Never ask for them in chat.
- Calm picture only: slow zoom and soft cross-fades. No flashes or shake (owner asked, 24 Dec).

## Agreed rules
- 25 Dec: the owner said no approval is needed for any video any more. `autopilot.yml` makes and posts the next unposted episode
  (see `posted.txt`) at about 8:30am, 1:30pm and 3:30pm UK, to all five places. Never repost a platform that succeeded.
- Catchy question first, calm voice pace, no spoken Sanskrit shloka (chapter and verse shown on screen), end with a question.
- Calm picture only: slow zoom and soft cross-fades. No flashes or shake.
- A different picture on each line (`art` is a list). Pictures in `art/scenes/`, no text on them. Ask before paying for new ones.
- Good, popular tags and all details filled on every upload. References must be accurate.
- Every video has a cover thumbnail (`thumb.py`). Keep 3 a day until the page has more content, then move to 2 (owner, 27 Dec).
- Follow `content/day04.json` as the template.

## Status, 25 Dec 2026
- Days 1-5 posted by hand. Days 6-14 are queued for the autopilot, enough until the morning of 28 Dec. Write more before then.
- Not done yet: weekly long video, daily and weekly reports. Unconfirmed: whether the public can see Facebook posts.
