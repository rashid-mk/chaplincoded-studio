# Chaplincoded Studio

A complete daily Instagram system for **[@chaplincoded](https://www.instagram.com/chaplincoded/)**. Every post shows a real Charlie Chaplin film still as the Tramp and carries one short reminder about motivation, self-improvement, self-help or building a better life. Each line is either a real Chaplin quote or film line with its source, or an original Tramp reminder clearly marked as a Chaplincoded original. The page uses the modern meme format of @mrbeanmemez: a familiar deadpan face, a sharp truth on a clean card, and a warm caption. It checks every file against Instagram's limits and publishes through the official Instagram API.

The first drop is **Sunday, 27 December 2026**, scheduled in **IST (Asia/Kolkata)** at **07:00, 10:00, 12:30, 16:00, 19:00 and 21:30**. The included bank covers seven days: 27 December 2026 to 2 January 2027.

## What you have

| Where | What it is |
| --- | --- |
| [Live preview](https://chaplincoded-studio-loh1cy-preview.freebuff.site) | Read-only review dashboard, hosted as a Freebuff Sites preview |
| `preview/dashboard-full.png` | Screenshot of the review dashboard |
| `dist/` after `npm run build` | Static dashboard ready for GitHub Pages or any static host |
| `public/posts/d1s1.jpg` ... `d7s6.jpg` | 42 ready posts, 1080 × 1350 JPEG, 4:5 |
| `public/data/feed.json` | Schedule, captions, alt text, image paths |
| `content/bank.json` | 42 Tramp reminders (21 real Chaplin lines, 21 originals) with captions and alt text, for 7 days |
| `assets/sources.json` | Film, author, file page and licence for each of the 12 public-domain Charlie Chaplin film stills |
| `scripts/render.py` | Renders the posts and builds the dashboard data |
| `scripts/generate_day.py` | Makes a new day of six posts by rotating the Tramp reminder bank |
| `scripts/publish.py` | Publishes due posts to Instagram; dry run by default |
| `.github/workflows/deploy.yml` | Builds and deploys the site, and adds each new day to the queue |
| `.github/workflows/publish.yml` | Publishes due posts every 15 minutes |
| `.skills/instagram-skill/` | The GitHub skill used for the format checks and submission workflow |

**No post has been sent to Instagram yet.** The preview dashboard is in Review mode. Publishing starts only after you add the Instagram secrets described below.

## The content system

The page bio set the lane:

> Laughing through the pain. Things we feel but never say. Daily dose of relatable chaos.

The reference study of **@mrbeanmemez** (6.5M to 8.6M followers, about 1,650 posts at research time) found the repeatable mechanics:

- A familiar deadpan comedy face on every image, posted many times a day.
- One sharp, shareable line printed cleanly on the image, often a self-help or mental-health truth that stings a little.
- The comedy of contrast: a funny face saying something unexpectedly wise.
- A warm caption that adds context, asks an easy question, and uses five hashtags.

Chaplincoded follows the channel name: **the face on every post is the real Charlie Chaplin as the Tramp**, in the bowler hat, toothbrush moustache, tight jacket and baggy trousers. The 12 base images are **real public-domain film stills** of Charlie Chaplin, sourced from Wikimedia Commons: *The Kid* (1921), *The Gold Rush* (1925), *The Circus* (1928), *Shoulder Arms* (1918) and *The Immigrant* (1917). No face is AI-generated, so the Tramp looks the same in every post. Each still is converted to black-and-white and cropped to 4:5. The file page, author and licence for each still are in `assets/sources.json`; the images themselves are in `assets/raw/`.

The Tramp is written as a **present-day character** in the captions: a blunt but warm voice for modern problems like overthinking, phone addiction, money stress, bad routines, boundaries and people-pleasing. He is less a museum quote machine and more the friend who tells you to get up, go to bed and answer the message. The bank has 42 lines, a mix of:

- **21 real Charlie Chaplin quotes and film lines**, with the film, book, interview or song credited in the footer and in the caption (for example `CHARLIE CHAPLIN · LIMELIGHT (1952)`).
- **21 original Tramp reminders**, written for this page in Chaplin's spirit and marked `CHAPLINCODED ORIGINAL` in the footer and caption. They are never presented as Chaplin's own words.
- Commonly misattributed lines, such as the "walking in the rain" and "self-love poem" quotes, are not used.

Each day has six rubrics built around the self-help and better-life lane, which gives the account a recognisable rhythm:

| Time (IST) | Rubric | What it covers |
| --- | --- | --- |
| 07:00 | MORNING MOTIVATION | Starting, discipline and getting up when you do not feel ready |
| 10:00 | SELF IMPROVEMENT | Small habits, routines, learning and self-respect |
| 12:30 | MIND & MOOD | Overthinking, peace, self-worth and emotional health |
| 16:00 | LOVE & PEOPLE | Boundaries, friendship, kindness and letting people earn their place |
| 19:00 | BETTER YOUR LIFE | Money, work, focus, ambition and work-life balance |
| 21:30 | NIGHT TALK | Rest, perspective, letting go and hope for tomorrow |

The visual system is deliberately consistent so the grid feels like one modern page:

- Full-bleed black-and-white film still of the real Charlie Chaplin as the Tramp, cropped to 4:5 for the feed with Chaplin's face above the text block.
- A crisp, straight white reminder card with heavy Inter type, an orange category pill, one orange-highlighted phrase and a `DAILY REMINDER` tag. No tilt and no washi tape: the old scrapbook look is gone.
- A small `@chaplincoded` chip at the top-left, and a footer credit such as `CHARLIE CHAPLIN · LIMELIGHT (1952)` or `THE TRAMP · CHAPLINCODED ORIGINAL`.
- A "bare" text treatment on half the posts, with the same category pill and bold type directly on the photo, for feed contrast.
- Captions: line under 125 characters, a short context note (with the practical takeaway), one question, exactly five hashtags mixing Chaplin tags with self-help tags.
- Alt text on every post for accessibility.
- AI content label off: the photos are real archival film stills, so the publisher defaults to `AI_LABEL=false`. Set `AI_LABEL=true` only if you switch the posts to AI-generated images. The captions are written for the page.

## See it locally

Requirements: Node 18 or newer, Python 3.10 or newer.

```bash
npm install
python3 -m venv .venv
.venv/bin/pip install pillow       # Windows: .venv\Scripts\pip install pillow
npm run dev                        # http://localhost:3000
```

The dashboard uses the files already in `public/`. If you change the quote bank or base stills, rebuild the posts:

```bash
.venv/bin/python scripts/render.py
# optional: re-crop the Chaplin stills in assets/raw/ into the 4:5 feed size
.venv/bin/python scripts/render.py --force-bases
```

Build the static site:

```bash
npm run build
```

The page fetches `data/feed.json` and `data/live.json`, so it works at a root domain or under a GitHub Pages project path.

## What the dashboard does

- Shows today's six, or the next six when you select another day.
- Switches between all queued days.
- Copies one caption, all six captions, or downloads a caption sheet as `.txt`.
- Opens any post in a detail view with full caption and alt text.
- Lets you download any post as a JPG.
- Explains the automation and the setup still needed.

The deployed dashboard is static and read-only on purpose. Captions and downloads work everywhere; publishing is done by `scripts/publish.py` or GitHub Actions, not by a browser button.

## How daily automation works

There are two moving parts.

### 1. Making the day

At **00:05 IST** every day, `.github/workflows/deploy.yml` checks whether today is already queued.

- While the 7-day campaign is running, the day already exists and nothing new is generated.
- After 2 January 2027, it runs `scripts/generate_day.py`, which:
  1. takes the next six sourced concepts from `content/bank.json` and moves a cursor forward;
  2. renders six new 1080 × 1350 JPEGs into `public/posts/`;
  3. adds the day to `public/data/live.json`;
  4. writes the plan and captions to `out/live/<date>/`;
  5. commits the generated images and state back to the repo.

The bank has 42 lines, so the same seven-day cycle rotates the reminders after 7 days. AI is not used to write or reword lines for this page.

The workflow then builds the site and deploys it to GitHub Pages, so the images are live at `PUBLIC_BASE_URL/posts/<id>.jpg` before the first post at 07:00.

### 2. Posting the day

`.github/workflows/publish.yml` runs every 15 minutes. It calls:

```bash
python3 scripts/publish.py --due --live
```

The publisher:

- picks every unpublished post whose scheduled time has passed;
- creates an Instagram image container with `image_url`, `caption` and `alt_text`;
- polls the container until it is ready;
- publishes it with `media_publish`;
- records the media ID and permalink in `state/published.json`, which is committed back so a post is never sent twice.

If the Instagram secrets are missing, the workflow runs a dry run instead of failing, so the site still deploys while you set things up.

The API limit is 100 published posts per rolling 24 hours. Six posts a day is well inside that. It is still a lot for a brand-new account, so watch the first week's saves, sends and follows and adjust the number of slots in `scripts/render.py` if the page feels noisy.

## Go live

You need a free Instagram **Creator** account and a Meta app. You do not need a Facebook Page for this setup.

### Step 1: Switch the account

In the Instagram app for `@chaplincoded`:

**Settings and activity → Account type and tools → Switch to professional account → Creator.**

Keep the account public. No app can publish to a personal account through the API.

### Step 2: Create the Meta app and token

1. Go to [developers.facebook.com/apps](https://developers.facebook.com/apps) and log in with a Facebook account. If this is your first time, click **Get started** and register as a Meta developer first.
2. Click **Create app**. Choose the **Other** use case, then app type **Business**. Give the app a name and your email.
3. In the app dashboard, left menu, find the **Instagram** product and click **Set up**. The **API setup with Instagram login** tab is added.
4. Open **Instagram → API setup with Instagram login**. Click **Add account**, add `@chaplincoded` (it must be public), and log in to it.
5. Click **Generate token** and copy the token. Dashboard tokens are long-lived and last about **60 days**.
6. Make sure the token has `instagram_business_basic` and `instagram_business_content_publish`. Add them in the same tab if they are missing.
7. Get your Instagram user ID by calling `/me`. Replace the placeholder with your token:

```bash
curl "https://graph.instagram.com/v27.0/me?fields=user_id,username&access_token=YOUR_TOKEN"
```

The `user_id` in the response is `IG_USER_ID`. Keep the token private.

If your app shows **API setup with Unified login** instead of Instagram login, it uses the host `graph.facebook.com`. In that case set `IG_API_HOST=https://graph.facebook.com` and `IG_API_VERSION=v27.0` in the workflow, and get `IG_USER_ID` from `/me/assigned_instagram_accounts`. `scripts/publish.py` accepts that host through the environment.

### Step 3: Create the GitHub repo and add secrets

1. Create a public GitHub repo and push this folder to `main`.
2. In the repo, open **Settings → Pages** and set **Source** to **GitHub Actions**.
3. Open **Settings → Secrets and variables → Actions → New repository secret** and add:

| Secret | Value |
| --- | --- |
| `IG_USER_ID` | The `user_id` from `/me` |
| `IG_ACCESS_TOKEN` | The dashboard access token |
| `PUBLIC_BASE_URL` | Your Pages origin, for example `https://YOURNAME.github.io/REPO`, with no trailing slash |

`AI_LABEL` defaults to `false` because the photos are real public-domain film stills. Set it to `true` only if you switch to AI-generated images.

No LLM key is needed. Daily content rotates the curated Tramp reminder bank.

4. Run **Actions → Deploy Chaplincoded Studio → Run workflow** once to deploy the current week.
5. Run **Actions → Publish due Instagram posts → Run workflow** with `dry_run` off only when you want to publish the first due post. For a safe check, leave `dry_run` on.

From then on:

- `deploy.yml` keeps the site and queue current.
- `publish.yml` sends the posts at the six times in IST, within 15 minutes of each scheduled time.
- A post that is more than 90 minutes late is skipped, not posted, so a late or broken run does not flood the feed. Change `MAX_LATE_MINUTES` to adjust this, or use `--post-id` to post a skipped one by hand.

### Test locally before going live

```bash
# 1. Confirm Instagram limits pass for every post
.venv/bin/python .skills/instagram-skill/skills/instagram-skill/scripts/ig_check.py public/data/plan.json

# 2. See what is due (touches nothing)
.venv/bin/python scripts/publish.py --due

# 3. Publish one post for real
export IG_USER_ID="..."
export IG_ACCESS_TOKEN="..."
export PUBLIC_BASE_URL="https://YOURNAME.github.io/REPO"
.venv/bin/python scripts/publish.py --post-id d1s1 --live
```

Never commit `.env` files or paste tokens into a chat. GitHub Actions secrets are the intended store.

### Token refresh

A long-lived Instagram token lasts about 60 days. Refresh it every 30 to 50 days, before it expires. It must be at least 24 hours old and still valid:

```bash
curl "https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token=YOUR_CURRENT_LONG_LIVED_TOKEN"
```

Put the returned `access_token` into the GitHub secret `IG_ACCESS_TOKEN`. An expired token cannot be refreshed; generate a new one in the Meta dashboard.

## Commands

```bash
# Dashboard
npm run dev
npm run build
npm run preview

# Render the full 7-day campaign from content/bank.json
npm run render

# Make six posts for a date by rotating the Tramp reminder bank
npm run daily -- --date 2027-01-03

# Publishing
npm run publish:dry
npm run publish

# One post, from one plan
.venv/bin/python scripts/publish.py --plan out/live/2027-01-03/plan.json --post-id 2027-01-03-s1 --live

# Instagram checks
.venv/bin/python .skills/instagram-skill/skills/instagram-skill/scripts/ig_check.py public/data/plan.json
```

## Files and folders

```text
.
├── assets/
│   ├── raw/                 12 real public-domain Charlie Chaplin film stills
│   ├── base/                4:5 1080×1350 black-and-white crops used by the renderer
│   ├── reference/           a copy of the Chaplin still also used as the circus_box scene
│   ├── sources.json         film, author, file page and licence for each still
│   └── fonts/               Inter and Instrument Serif, with OFL licences
├── content/
│   ├── bank.json            42 Tramp reminders (real lines + originals) for 7 days
│   ├── live/                generated day JSONs, after the campaign week
│   └── state.json           bank cursor, created on first live generation
├── scripts/
│   ├── render.py            base prep, post renderer, feed + plan builder
│   ├── generate_day.py      daily bank rotation + render
│   └── publish.py           Instagram API publisher and dry run
├── public/
│   ├── posts/               42 rendered posts plus any later live posts
│   ├── data/                feed.json, live.json, plan.json
│   └── favicon.svg
├── preview/                 contact sheets, dashboard screenshots, check.json
├── deploy/                  small worker for Freebuff Sites, plus site-id.txt
├── freebuff-site.json       Freebuff Sites manifest (serves dist/)
├── src/                     React dashboard
├── state/                   published.json, created after the first live post
├── out/live/                generated day plans and caption sheets
├── .github/workflows/       deploy.yml and publish.yml
├── .skills/instagram-skill/ GitHub skill used for checks (MIT)
└── .env.example
```

## What is checked and what is not

Checked:

- All 42 posts pass the skill's `ig_check.py`: JPEG, RGB, 1080 × 1350, 4:5, under 8 MB, captions under 2,200 characters, five hashtags or fewer, first line under 125 characters.
- `npm run build` passes TypeScript and Vite.
- The bank was audited: 42 concepts, 7 per rubric, 21 real Chaplin lines and 21 marked originals, source on every post, every highlighted phrase present in its line, no caption over 2,200 characters, exactly five hashtags, and every first line under 125 characters.
- Daily generation was tested for 3 January 2027 in a temporary folder.
- Publisher dry runs work from both the site feed and a live-day plan. A live run against a local mock server passed the create, status, publish, permalink and duplicate-guard steps. It confirmed the container sends `image_url`, `caption` and `alt_text` without `is_ai_generated`. The late-post skip rule was also tested.
- The dashboard was rebuilt and opened in a browser: the hero copy and rubric labels loaded, day switching, Copy caption and the detail modal worked, and the 390 px mobile view had no page overflow. The preview was redeployed and its `feed.json` served the new labels and scenes. The screenshots in `preview/` were updated.
- The 42 posts were re-rendered from the 12 real film stills. Contact sheets and rendered posts were viewed to confirm that Chaplin's real face is clear and above the text on every scene.

Not checked here:

- No real Instagram API call was made. You need to connect the account and token first.
- The two GitHub Actions workflows were not run on GitHub.
- The 12 stills are real film frames and publicity photos from Charlie Chaplin films of 1917 to 1928. Each is marked Public domain on its Wikimedia Commons file page. Copyright terms differ by country, and name or likeness rights can last longer than film copyright. Check the rules for your market before you publish. This is a fan page, not an official Charlie Chaplin account.

## Skills and licences

- Format checks, rules and workflow: [social-media-skills/instagram-skill](https://github.com/social-media-skills/instagram-skill), MIT.
- Fonts: Inter and Instrument Serif, SIL Open Font License (licence files in `assets/fonts/`).
- Film stills: 12 public-domain Charlie Chaplin stills from *The Immigrant* (1917), *Shoulder Arms* (1918), *The Kid* (1921), *The Gold Rush* (1925) and *The Circus* (1928), from Wikimedia Commons. See `assets/sources.json`.
- Real lines: short quotations from Charlie Chaplin's films, books, interviews and songs, credited on every post.
- Original Tramp reminders: written for @chaplincoded and marked `CHAPLINCODED ORIGINAL` on the post and in the caption.
- Captions and dashboard copy: written for @chaplincoded.
- Not affiliated with the Charlie Chaplin estate, Roy Export, or any official Chaplin page. No Mr Bean assets or copy are used.
