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

## Status, 27 Dec 2026
- Autopilot posts day13 onwards by itself. Episodes are written up to day56, about two weeks at 3 a day. Write more before about 9 Jan.
- GitHub's timer is often late or misses runs. A missed slot can be posted by running `autopilot.yml` with `dry_run` false.
- Not done yet: weekly long video, daily and weekly reports. Unconfirmed: whether the public can see Facebook posts.

## Second channel: Mind Muscle Meld (rule from the owner, 2 Jan 2027)
- Gita Geek and Mind Muscle Meld must NEVER mix. Keep separate content folders, workflows, posted lists and artwork.
- Mind Muscle Meld uses only secrets starting `MMM_` for accounts (the Google client ID, secret and Gemini key are shared). Never fall back to a Gita Geek secret.
- Before posting, check the Facebook Page and Instagram names are the right ones and stop if not. First YouTube upload private.
- Keys tested 2 Jan (`check_mmm.py`, branch `claude/check-mmm`). `MMM_FB_PAGE_ID` has stray spaces: strip all values. Nothing posted yet.

### MMM status, 2 Jan 2027
- Live: `mmm-autopilot.yml` posts 2 English + 1 Hindi a day (about 12:41, 14:41, 18:41 UK) from `mmm/queue/` (order in `mmm/posted.txt`). Written up to 044 (through 16 Jan); write more with `mmm/gen.py` format, hashtags fitted to each topic (5 max).
- 001 and 002 posted to all five places. YouTube custom thumbnail refused until the owner verifies the channel by phone.
- A public 2 second test clip (youtube.com/shorts/julRNbCByrQ) was uploaded by mistake; owner asked to delete it.
- Owner has not yet decided on adding glow/dust effects to Gita Geek. Do not change Gita Geek without a yes.

### 2 Jan 2027, evening
- Owner approved golden dust + spoken-word highlight for Gita Geek; now in `make.py` on main. Approved videos can be placed in `ready/<episode>.mp4`.
- The repo is public, so Actions minutes are not limited. Keep it public. Missed posts come from GitHub's late timer; late catch-up times added.
