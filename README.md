# Melon video studio

Standalone, zero-credit production queue for @themelon.app. This is a **rebuilt** studio, not a recovery of the previous HyperFrames project. It uses a native FFmpeg/ASS template with a local Kokoro voice adapter, Pixabay and a private owned-asset registry. No Instagram credentials, app/website integration, paid API, or publishing code. HyperFrames is not required or currently integrated; the original installation/templates were unavailable.

## Status and requirements

- Python 3.11+ (Windows may need the free `tzdata` package), FFmpeg/FFprobe on PATH with libx264/libass, DejaVu Sans font, local Kokoro with its language/voice weights cached, existing Pixabay API key, official Melon logo and/or privately owned clips.
- Install Kokoro and its dependencies from the official upstream instructions: https://github.com/hexgrad/kokoro (including soundfile/numpy, platform phonemizer dependencies). Test model/voice loading before running the worker. The worker sets Hugging Face offline mode; no paid voice fallback. This repository does not contain weights or a key. No automatic package installation.
- Pixabay API: https://pixabay.com/api/docs/ and https://pixabay.com/service/license-summary/. Use a valid account/key and obey limits/terms; automated choice is only a candidate. Check that each actual clip is genuine, relevant and cleared for the intended use (including third-party rights). Keep all footage private; never commit it.
- Google Drive Desktop or an equivalent private sync folder for cross-machine handoff. A single trusted local worker with its SQLite database on a **non-synced** disk. Do not share with the public. Never run multiple workers against different local DBs for the same shared folder.

## Setup (Windows PowerShell)
### Quick launcher
With Google Drive for Desktop signed in and the six folders synced, run the following in a Windows PowerShell window after cloning the repository (or from your existing clone after pulling changes):
```powershell
python launch.py
```
The launcher detects the dedicated Drive folder or asks for its local path, confirms the folder, initializes the private runtime config if absent, prompts for an official PNG logo if needed, accepts the existing Pixabay key in hidden input (never saves it), checks a read-only Pixabay search and offline Kokoro narration, then starts the worker. It blocks instead of starting on missing prerequisites. The API key is kept in the worker's process environment while running; no key is written to disk. The Windows launch path and real providers have not been tested in the isolated build environment; folder detection has a unit test. Keep the worker window open. No software is installed automatically.

### Manual setup
Clone this repository and open it:
```powershell
git clone https://github.com/OkmenAli/melon-video-studio.git
cd melon-video-studio
python --version
ffmpeg -version
ffprobe -version
```
Choose a private local runtime folder and a separate synced folder. Change the Drive path to the actual private folder shown on your computer.
```powershell
$private = "$HOME\MelonStudioPrivate"
$shared = "G:\My Drive\Melon Video Studio"
New-Item -ItemType Directory -Force $private | Out-Null
Copy-Item config.example.json "$private\config.local.json"
```
Place the real official `logo.png` inside the private folder. Edit `config.local.json` privately to set the voice and approved owned clips, if desired. Example owned asset registry (use relative file paths inside the private runtime; never add private paths to the public repository):
```json
{"owned_assets":{"farm-2026-001":{"file":"clips/farm-001.mp4","source":"Owned recording, Dec 2026","rights":"Owner confirmed commercial Instagram usage","genuine":true}}}
```
Set the API key only in the running shell (input hidden), not in source or chat:
```powershell
$secret = Read-Host "Pixabay API key" -AsSecureString
$env:PIXABAY_API_KEY = [System.Net.NetworkCredential]::new("", $secret).Password
Remove-Variable secret
python studio.py --shared "$shared" --private "$private" worker
```
Keep the machine powered on. Close the window to stop; use Windows Task Scheduler only after confirming setup, and keep any credential in your own secure local environment. Avoid unexpected charges; use existing/free resources and stop if quota is exhausted.

## Request contract: ChatGPT -> studio

The worker reads JSON files placed in `Requests/` of the private synced folder, in a single trusted account. Upload one file per original topic. Do not set `test_only` on production requests. Full shape is in `examples/fixture.json` (fixture cannot be submitted). For production, use genuine, independently researched evidence and meaningful scene queries, not test text. Fields:

- `title`, `topic`, `caption`, `hashtags` (max 15, total caption <= 2200 including AI narration disclosure), `editing_instructions`.
- `sources`: 1–12 objects with unique `id`, `title`, HTTPS `url`, `supports` (which exact claim it supports), `accessed` date, `verified: true`. ChatGPT must open the primary sources and fact-check each claim before submission. The validation checks structure and reviewer attestations, not scientific truth.
- `research_verified: true`, `ai_disclosure: true`.
- `scenes`: 5–12 objects. Each has `narration`, `visual`, `headline`, `editing`, `source_ids` (matching source IDs), and either `query` (Pixabay search terms) or `owned_asset` (trusted configured ID). Optional `stat` (verified short statistic), `focus_x` and `focus_y` (0–1 crop focus), `transition` (`fade` default or `cut`). Text editing notes are retained for review, not interpreted as arbitrary executable instructions. 65–155 words (aim for about 100–110 words for 50 seconds), up to 25 per scene; `narration_script` must exactly join the scene narrations with single spaces. Use a compelling first headline/narration, compact captions, and short sources. Avoid repetitive topics and scripts.
- Aim for 50 seconds; allow 30–80 seconds total, including the 2-second branded outro. 80 seconds is the hard maximum. Actual narration timing determines the scene lengths; if outside range the job fails rather than speeding up arbitrarily.
- Upload to the private Drive folder via ChatGPT; inspect `Receipts/request-<content-hash>.json` for acceptance and deterministic job ID. If the connector cannot upload JSON bytes, save the request in that folder locally. No public repo issue or branch contains production requests.

Local CLI alternatives:
```powershell
python studio.py --shared "$shared" --private "$private" submit path\to\request.json
python studio.py --shared "$shared" --private "$private" once
python studio.py --shared "$shared" --private "$private" status
```

## Rendering and review

Worker reserves one job transactionally. A script hash deduplicates normalized identical scripts; asset IDs and exact SHA-256 hashes prevent exact footage reuse, including across jobs on this database. Similar topics/near-duplicate edits and visually altered clips still require editorial review. Each new production day allows at most ten distinct started jobs; retries use backoff, transient errors get up to three attempts, structural/quality/rights failures require a corrected new original request. No low-quality fallback.

Local Kokoro generates measured-duration caption phrases; narration is concatenated with short gaps, and subtitles are burned into the 1080x1920 video. The fixed template provides high-contrast white subtitles, headline, optionally animated statistic, source label, concise fade or cut, and provided brand logo in the outro. Clips are center/focus-cropped without looping. Video is H.264/AAC, 30 fps, yuv420p, fast-start MP4, loudness normalized, then probed and decoded to check format, duration and audio levels. Automatic checks cannot certify pronunciation, truth, crop aesthetics, relevance or rights.

Success yields `Review/<id>/video.mp4` and `metadata.json`. Metadata contains duration, request sources, caption, media provenance, hash, technical QC, status. Metadata is emitted after the MP4; confirm both synced and hash matches. Review actual video/audio, every claim and license. No publishing until explicit review checks pass. Upload a JSON file to `Actions/`:
```json
{"action":"approve","job_id":"<id>","sha256":"<video sha256>","reviewer":"ChatGPT actual media review","checks":{"footage_relevance":true,"license_and_rights":true,"no_watermarks":true,"crop":true,"subtitles":true,"audio_pronunciation":true,"claims_and_sources":true,"branding":true,"no_reused_footage":true,"ai_disclosure":true}}
```
Set checks true **only after** actual confirmation. Reject otherwise with `{"action":"reject","job_id":"<id>"}`. Approved media is copied to `Completed/<id>/`. Review and Completed may both contain an MP4; delete archival review copies only after keeping the database and needed records. Shared folder space is limited: monitor quotas and archive completed media privately. Preserve SQLite database and receipts. Never delete the DB to retry.

## ChatGPT -> Metricool handoff (no direct publishing by studio)

1. Read Metricool scheduled/published posts and analytics for brand 8817820 first; respect the currently authorized daily **publication** limit and platform rules. Production target is ten/day, not permission to exceed the posting cap. Skip if media, upload or review is unavailable.
2. Read approved metadata and verify video hash/actual quality. Upload a unique reserve action: `{"action":"reserve","job_id":"<id>","sha256":"<hash>","action_nonce":"<new UUID>"}`. Wait for the matching action receipt in `Receipts/`. Its unique claim is required. The worker refuses a second independently keyed reservation. Re-reading an identical action returns the original receipt, **not authorization to post again**.
3. Transfer the approved video bytes via a supported private media upload mechanism to Metricool. If Metricool requires a reachable media URL and the private file cannot be transferred, stop; never make Drive public or assume Dropbox/Drive preview links are playable media URLs. No live transfer has been proven here.
4. Use Instagram **TRIAL_REEL**, `autoPublish: true`, `shareTrialAutomatically: false`, no main-feed sharing, no extra spend, appropriate AI disclosure. Verify success with Metricool and obtain the confirmed post ID. Then submit `{"action":"confirm","job_id":"<id>","claim":"<claim>","metricool_id":"<confirmed id>","url":"<confirmed url, if returned>"}`. Never invent results. The action receipt/SQLite state is authoritative; media metadata is an immutable approval snapshot.
5. If scheduling fails or is uncertain, leave reservation locked. Inspect Metricool history before taking any action. Do not retry automatically. The conservative lock prevents accidental duplicate publication; a manual database reconciliation by the owner is needed after verifying no post exists. Worker never contacts Metricool. As of initial testing, Drive authentication and Metricool media transfer were not available, so this handoff is not yet demonstrated.

## Testing and recovery

```powershell
python -m unittest discover -s tests -v
python studio.py --shared "$shared" --private "$private" fixture examples/fixture.json
```
Fixture creates a 30–50 second synthetic technical MP4 locally under the private runtime, with test-pattern video and tones, marked DO NOT PUBLISH. It never enters the production queue or Completed. It tests rendering, hard captions, format and audio signal, not genuine footage, natural narration, factual accuracy or brand identity. Use separate test folders if testing a live setup.

`Failed/` contains actionable reasons; `status` lists job states. Logs are in the SQLite events table. After verified worker termination, recover a stranded render by ID using `recover <id> --worker-stopped`. Do not recover reservations this way. Back up local DB, config, licensed evidence and media hashes securely; losing the DB loses deduplication history. Only one trusted user/account may write to Requests and Actions; anyone with write access could fake a review. Keep the sync folder private and restrict access.

## Initial validation
- 9 unit tests cover request guards, exact duplicate detection, unavailable assets, retries, review gates, reserve/confirm, single-worker lock and cue length.
- Rendered and visually sampled a 38.416-second 1080×1920 H.264/AAC 30fps synthetic fixture. Full decode passed; signal RMS -15.53 dBFS / peak -5.60 dBFS.
- Actual Pixabay requests, local Kokoro model, official logo, stock footage commercial rights, true pronunciation, Google Drive synchronization and Metricool upload are **not tested** in this isolated host. A production run must pass real review before it is publishable.

## Upbeat “DID YOU KNOW?!” format (V2)

Requests with `"style":"did_you_know_v2"` must begin the narration with "Did you know", contain 7–12 brief scenes, use hard cuts, and include `required_tags` for each stock-footage query. Optional `exclude_tags` block irrelevant footage; animated/cartoon tags are filtered. Upload these requests inside the private `Requests/V2/` subfolder: old workers do not consume this nested queue. The upgraded worker consumes both queues. Use a fresh script and job ID to replace rejected videos; do not reuse their footage.

V2 generates each full scene in one local Kokoro call for more fluid phrasing, instead of synthesizing arbitrary eight-word chunks. It uses Kokoro English token timestamps for short captions, checks the reconstructed caption wording against the script, animates the opening headline, and makes hard cuts. Spell numbers/acronyms out in narration. Optional private config settings: `energetic_speed` (default 1.16, clipped to 1.0–1.3) and `energetic_voice` (defaults to existing configured cached voice). Only use voices already cached locally; no paid model or download is added. Actual audio still requires listening and approval; token alignment does not verify pronunciation or voice expressiveness. Tag filters are not visual proof; reject irrelevant or incorrectly labelled footage. No background music is added unless a separately approved, properly licensed track is available and integrated. The existing template and classic queue remain supported.

To activate a revision on a running Windows studio, stop the worker with Ctrl+C while idle, then in the existing clone:
```powershell
cd "$HOME\melon-video-studio"
git pull
py -3.11 launch.py
```
Do not reset the database or launch a second worker. Keep the private config, assets and key private. Review V2 exports before publication. Technical validation and mock timestamp tests do not certify real-world narration quality.
