# Gita Geek handover (read this first in a new chat)

Hindi Bhagavad Gita shorts for YouTube, Instagram and Facebook. The owner works from a phone and is not technical.

## How it runs (GitHub Actions on this repo)
- `make-video.yml` (input `episode`, e.g. day05) renders `content/<episode>.json`; the video is pushed to branch `preview` as `<episode>.mp4`.
- `post-video.yml` posts it: inputs `run_id` (of the make run), `episode`, `youtube`, `instagram`, `facebook`, `instagram_story`, `facebook_story`, `youtube_private`.
- `make-art.yml` creates any missing scene listed in `gen_art.py` (paid, about 3p each). Ask the owner before generating more.
- Keys are in GitHub repository secrets. Never ask for them in chat.
- Calm picture only: slow zoom and soft cross-fades. No flashes or shake (owner asked, 24 Dec).

## Agreed rules
- Never post without the owner's "yes" for that video. A "yes" means all five: YouTube, both Reels, both Stories.
- Do not repost a platform that already succeeded.
- UK times: 8:30am, 1:30pm, 3:30pm.
- Catchy question first, calmer voice pace, no spoken Sanskrit shloka (chapter and verse shown on screen), end with a question.
- A different picture on each line (`art` is a list in the episode file). Pictures in `art/scenes/`, no text on them.
- Good, popular tags and all details filled on every upload. References must be accurate.
- Follow `content/day04.json` as the template.

## Status, 24 Dec 2026
- Day 1, 2 and 3 posted. Day 4 approved for 3:30pm on 24 Dec (make run 51604373395); check the Post video runs before assuming.
- Days 5-7 are written in content/. Day 7 (Sudama) has no Sudama picture yet. Next after Day 5: Topic calendar: 5 patience, 6 the soul never dies, 7 Sudama and Krishna (Bhagavata Purana, not the Gita: label it so),
  8 stop worrying, 9 true success, 10 conquering the mind, 11 Krishna's biggest lesson, 12 stop comparing, 13 ego, 14 joy and sorrow.
- Not done yet: daily scheduled routine, weekly long video, daily and weekly reports.
- Unconfirmed: whether people outside the owner's account can see Facebook posts (Meta app is unpublished).
