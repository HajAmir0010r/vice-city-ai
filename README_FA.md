# VICE CITY AI — GTA VI Reels Starter

A free, no-paid-API starter that runs on GitHub Actions and produces two vertical MP4 news-digest reels per day from public GTA VI news RSS headlines and a locally supplied library of official Rockstar screenshots.

## Important limits

- This first version is **automation, not a fully intelligent AI agent**. It discovers recent headlines from Google News RSS, selects two topics, and turns headline/snippet data into a Persian news-digest reel using templates. It does not invent game facts.
- Images are selected from the image library you add once. It does not scrape Google Images or download random third-party screenshots.
- For reliable topic/image matching, add image descriptions/tags to `assets/manifest.csv`.
- Output is silent MP4 by default. You can add a licensed music file later if you have permission to use it.
- GitHub Actions scheduled runs may be delayed. Artifacts are available in the repository's Actions tab; the workflow does not automatically publish to Instagram.
- Public Rockstar media is copyrighted. Follow Rockstar's current media/creator guidelines and applicable copyright rules. Use official media and don't imply endorsement.
- GitHub Actions usage for public repositories is generally free on standard GitHub-hosted runners, subject to GitHub's limits and policy.

## Setup from Android

1. Sign in to GitHub and create a **public** repository named `vice-city-ai`.
2. Download and extract this ZIP.
3. Upload all extracted files/folders to the repository root using GitHub's website (Add file → Upload files).
4. Open `assets/manifest.csv`. It explains the image-tag format.
5. On Rockstar's official GTA VI media page, download the official screenshot collection:
   https://www.rockstargames.com/VI/media
6. Extract the screenshots on your phone. Upload a selection of relevant JPG/PNG files into `assets/`.
7. Add one row per image to `assets/manifest.csv`, for example:
   `vice-city-night.jpg,"vice city, skyline, night, city","https://www.rockstargames.com/VI/media"`
   Use only tags that accurately describe the actual screenshot.
8. In GitHub, open Settings → Actions → General. Ensure Actions are enabled.
9. Open the Actions tab → `Build GTA VI Reels` → Run workflow to test.
10. After it completes, open the run → Artifacts → download `gta-vi-reels`.
11. To receive two scheduled runs daily, leave the workflow file enabled. Default schedule is 06:00 and 14:00 UTC. Change the cron expressions in `.github/workflows/reels.yml` if you want different times.

## What appears in each run

- `reel_1.mp4` and `reel_2.mp4`
- `reel_1_caption.txt` and `reel_2_caption.txt`
- `run_report.json` with source headlines and image selections

## Image library rules

The script matches keywords from the headline to the tags in `manifest.csv`. If no matching image exists, it uses a neutral gradient background rather than pretending an unrelated image is relevant. The initial image-library setup is the only manual image-curation step.

## Privacy and API keys

This starter does not need a Gemini API key, paid API, or other secret. Never put passwords, tokens, or private account data in repository files.

## Troubleshooting

- If the workflow says there are no image assets, upload at least 3 official screenshots into `assets/` and add them to `manifest.csv`.
- If a screenshot is never selected, add accurate Persian or English keywords to its manifest row.
- If the RSS feed is temporarily unavailable, the workflow uses safe evergreen topic templates and marks the report as fallback.
- If the MP4 cannot be rendered, check the Actions log for FFmpeg/Pillow errors.
