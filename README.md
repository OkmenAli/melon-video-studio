# Melon video studio — original HyperFrames restoration

**Production engine: HyperFrames 0.10.42 and GSAP.** This worker replaces the rejected Pixabay + FFmpeg/ASS + default Kokoro montage. The founder's original project has been recovered at `%USERPROFILE%\Projects\melon-video-studio`. Its source is not overwritten by this worker.

This repository is a separate queue/renderer, cloned at `%USERPROFILE%\melon-video-studio`. Do not put it inside the Melon app, website, or original studio. No Instagram publishing code, no paid APIs, no stock search, no required API key, no default synthetic voice. FFmpeg is used only for video/audio format checks (and technical test assets); HyperFrames creates and renders the compositions.

## Recovered original workflow
The directly recovered `NanoWater/index.html` is 44.5s, 1080×1920, with 94 separately timed elements: 14 precisely placed video snippets, scene-specific typographic foregrounds, headline and source treatments, research cards, particle graphic, 10-dot animated ratio, 160ms whip effects, measured subtitle clips and a single pre-mixed `assets/mix.wav` audio track. Original CSS uses Impact/Arial/Georgia, cobalt and yellow, and a short official logo outro. Other topics use distinct colors and visual treatments. The styles and original NanoWater authored HTML/captions/timing are in `templates/` and `original-reference/NanoWater/`. Preserve every original local project. The reference is **not** a new publication or a ready-to-render standalone package, since its original private media is not in Git. Do not reuse the old footage or old script for a new Reel.

The uploaded source archive deliberately excluded MP4/WAV/photos/fonts. Cached API-description JSON indicates historical exploration of Kokoro-based services; it does NOT identify the actual voice used to produce NanoWater. No replacement voice is silently chosen. Restore the approved original narration workflow; until confirmed, block new production. Original audio and media must be sourced/reviewed as part of each job. Actual audio is mandatory, matched to narration/caption timestamps.

## December 19 — evidence-first retention update (use for new jobs)

The research playbook compared 50 public TikTok outliers using displayed
views / usual views, with four additional Instagram multiplier-only examples.
The sources are third-party snapshots, not proof of unpaid distribution or causal
virality. Melon's limited returned Reel results indicated a retention problem:
test distinctive hooks and visual proof rather than more nearly identical videos.

**New default:** `style: "evidence_first_hyperframes"`. Existing classic requests
(`did_you_know_hyperframes`) remain supported without migration or changing history.
All 6 new profiles still use HyperFrames/GSAP and the existing secure queue.
Select one `format` and write `production_angle` and `payoff` in the request:

| Format | Opening | Evidence and pacing |
|---|---|---|
| label_reveal | Hold the actual product / point to the exact wording | Flip the label, show readable close-up, explain only the verified finding |
| side_by_side | Two actual products in the first shot | Compare equally framed real labels, normalize quantity, reveal difference |
| physical_demo | The unusual result or action immediately | Genuine demonstration, observed result and limitations; no fake experiment |
| price_quiz | Ask which real product costs less per unit | Real receipt and weight, suspense followed by actual answer |
| local_story | Person, food, or farm in frame one | Genuine maker footage and verified answers; warmer rhythm |
| documentary | A concrete surprising question | Real evidence, numbers with context, then a useful takeaway |

Aim for 20–35 seconds total, 40–50 only when the story justifies it; no padding
to reach duration. The validator accepts 18–48 seconds before the 1.2s outro,
or up to 78 seconds before the outro for documentary. 5–36 measured editorial
beats of 0.65–8 seconds, at least three distinct real footage beats (four
for demos and local stories), exact asset identity, unique media and required
profile-specific evidence. First beat <=2s, 2–9 concrete hook headline words,
and actual narration starts immediately. Do not require "Did you know?!";
use it only when natural. 30–155 spoken words within the measured audio length;
do not stretch speech. Use existing scene schema and asset manifest below.
The old 12-scene / 65-word / 30-second constraints apply only to the classic
format. Natural foreground footage and clean caption design are primary;
a brief official logo outro replaces long CTAs. Licensed music is optional
for evidence-first if the narration or authentic reviewed mix works without it;
keep actual voice review, alignment, sound and disclosure mandatory.

For research, use the saved `Melon-Viral-Research-Playbook.md` and
`Melon-Viral-Production-Briefs.json` in the founder’s private ChatGPT Library.
Do not publish these private planning files in Git. Their scripts are briefs,
not fully timed requests, and may overlap prior content; check the actual history.
Verify real packs/locations, receipts, ingredient lists, and actual footage.
Use the founder-accepted Bella reference profile only where available and
audibly suitable, or genuine natural approved voice; never clone without consent.
No automatic stock keywords, no paid services, no staged allegations or fake UGC.

Test varied opening frames/angles (one variable per test), track >3s view rate,
average watch time as a percentage of duration, shares/saves per 1,000 reached,
and actual attributable follows where available, at comparable 24h/72h ages.
Don't infer success from a small sample, fabricate insights or guarantee 10K.
Do not automatically repost the same asset; create distinct evidence/angle.

## Windows — one-time transition

Stop the old worker (Ctrl+C in its PowerShell window). Then run:

```powershell
cd "$HOME\melon-video-studio"
git pull
py -3.11 launch.py
```

The launcher verifies the original project and existing private Drive handoff. If the pinned free npm packages aren't available in this queue repository it runs a free dependency install once. No API key required. Keep this window open. The original studio is left unchanged. The launcher copies the actual original NanoWater logo privately when available, without exposing it in Git. The local SQLite database and prior receipts remain; old queued/review/ready/rendering versions are blocked, not deleted. Already scheduled/reserved history stays intact. Never run old and new workers against the same database concurrently.

To inventory a recovered native composition locally without rendering or altering anything:

```powershell
py -3.11 original_native.py NanoWater
```

To make a **private test** of the actual original NanoWater composition (not a new Reel):
```powershell
py -3.11 original_native.py NanoWater --render-test
```
This snapshots referenced local media and HTML into `%USERPROFILE%\MelonStudioPrivate\original-tests\` and substitutes a local GSAP package for the historical CDN. No public sharing.

## Automated private production handoff

The trusted writer is ChatGPT or the original Codex authoring workflow. Use the existing private synchronized Drive folder, containing Requests, Actions, Review, Completed, Failed, Receipts. New requests go **only** in `Requests/HyperFrames/<name>.json`. Old root and V2 requests are never ingested. The queue does not automatically download arbitrary internet urls, serve files publicly, or select stock from a keyword search.

Provide a **fully authored**, fact-checked and timed request. The classic fields below remain valid; for new work select the evidence-first style and apply the profile-specific bounds above:
- `style: "evidence_first_hyperframes"` (preferred; include format, production_angle, payoff) or `"did_you_know_hyperframes"` (classic), title, topic, caption, hashtags, editing_instructions, research_verified: true, ai_disclosure: true (disclosure reviewed; actual metadata specifies synthetic narration status).
- `sources`: unique id, title, HTTPS URL, exact supporting claim, accessed date, verified: true. Open and verify primary sources before submitting. No fabricated or misleading health claims.
- `narration_script`: actual spoken transcript, joined from nonempty scene narration. Evidence-first: 30–155 words, specific natural hook; classic: 65–155 words and **Did you know?!**.
- `scenes`: 12–36 distinct editorial beats, each with measured start/end (contiguous, 0.65–8s), kind, kicker, concise headline, narration (may be empty for a visual-only beat), visual and editing notes, source_ids, optional focus_x/y and media_start. 28–78s before the 2s branded outro. Six or more unique genuine footage beats and at least four scene types.
  * hook / footage: curated video asset_id, crop focus and trim; fast 0.8–2s cuts are preferred.
  * paper: source screenshot asset_id, legible paper title/citation. No fake article.
  * stat: exact sourced stat, stat_context, optional ratio; decile ratios get a 10-dot diagram, not rounded misrepresentations.
  * compare: items with two curated product photo asset_id and labels.
  * product / diagram: genuine verified product photo or source visual asset_id.
  * reveal: short animated headline over editorial color, no substitute stock.
- `narration_asset`: reviewed original-style complete voice recording. `music_asset` licensed music bed or `mixed_audio_asset` reviewed original-style full mix bound by voice SHA and script. Do not use both. `captions` array of measured {start,end,text}, non-overlapping short phrases matching actual recording. Using original local Whisper or real measured alignment is permitted; estimating timestamps/word proportions is not.
- Every asset must be curated, relevant, rights-cleared with source and SHA-256. No Pixabay. No copyrighted repost, no fake genuine footage, no previous footage reuse. Research/product screenshots must have lawful provenance for intended use.

Job ID is deterministic: first 32 hex of SHA-256 of normalized lowercase, whitespace-separated word tokens in the joined spoken transcript (see identity in studio.py). To transfer assets without editing private config, create `Requests/HyperFrames/Media/<id>/manifest.json` and its asset files in the same private directory before the job is submitted. Manifest schema:
```json
{
  "job_id": "<id>",
  "assets": {
    "<unique-asset-id>": {
      "kind": "footage",
      "file": "clip.mp4",
      "source": "Actual original creator or verified source URL",
      "rights": "Actual applicable license and intended-use permission evidence",
      "sha256": "<sha256>",
      "reviewed": true,
      "genuine": true
    }
  }
}
```
`kind` may be footage (MP4/MOV/WebM), paper/product_photo (PNG/JPG), narration/music/mix (WAV/MP3/M4A). Narration additionally requires `transcript`, the exact `captions` array, `voice_reviewed:true`, and a boolean `synthetic`. Mix additionally requires `voice_sha256` and `transcript`. For local assets, use `curated_assets` in private config with the same fields and local relative paths. Never put assets or private configs in the public repo. The production request is data-only; uploaded arbitrary HTML or JS is not executed. Complete authorized media must be paired with the fully timed scene request. If the exact audio or any required asset is unavailable, stop, report it; don't generate a low-quality replacement.

## Render & review
The worker renders either the original NanoWater-derived classic composition or the new evidence-first HyperFrames composition, with separate timeline layers for footage, graphics, citations, transitions and captions. It checks layout, browser validation and H.264/AAC 1080×1920 30 FPS, profile-specific duration, audio decode and levels. Source/voice appropriateness, rights, pronunciation, genuine footage, visual quality and actual logo require actual review; an automated test does NOT certify them.

`Review/<id>/video.mp4` and `metadata.json` are exported only after actual rendering and technical checks. Metadata contains engine, style, checksum, sources, caption, duration, assets and branding hash. Verify the actual whole video and pronunciation/audio before approving. Never approve a prior version, duplicate, unverified item or technical test.

```json
{"action":"approve","job_id":"<id>","sha256":"<video SHA256>","reviewer":"ChatGPT actual media review","checks":{"footage_relevance":true,"license_and_rights":true,"no_watermarks":true,"crop":true,"subtitles":true,"audio_pronunciation":true,"claims_and_sources":true,"branding":true,"no_reused_footage":true,"ai_disclosure":true}}
```
Place JSON in Actions; only set flags actually verified. Reject via `{"action":"reject","job_id":"<id>"}`. Approved video is in Completed with matching checksum and approval receipt. Reserve once via `{"action":"reserve","job_id":"<id>","sha256":"<hash>","action_nonce":"<new UUID>"}`, read reserved receipt and claim. Check Metricool before scheduling. Only TRIAL_REEL, autoPublish true, shareTrialAutomatically false, approved caption, appropriate AI disclosure, at most 6 including prior trial posts per Toronto calendar day. Private media upload only; if unsupported, stop rather than making Drive public. Confirm only after Metricool success via `{"action":"confirm","job_id":"<id>","claim":"<claim>","metricool_id":"<confirmed ID>","url":"<confirmed planner URL>"}`. Do not automatically retry ambiguous publication.

## Tests

```powershell
py -3.11 -m unittest discover -s tests -v
py -3.11 preview_hyperframes.py "$HOME\MelonStudioPrivate\style-test" --render
py -3.11 integration_test.py "$HOME\MelonStudioPrivate\fixture-test"
py -3.11 integration_evidence.py "$HOME\MelonStudioPrivate\evidence-fixture-test"
```

Validation on isolated host: 15 unit tests passed; 12-second style preview passed browser/contrast and 10-sample layout checks; 42-second native HyperFrames fixture rendered 1080×1920 H.264/AAC, 30 FPS; complete decode and audio signal passed. The fixture is not evidence of real narration quality or rights. The technical previews have marked placeholder media and/or test tones, never enter Review or Completed, and must not be published. Unit tests cover failures, retries, previous renderer quarantine, duplicate prevention and approval/claim checks. The original source archive is not a complete audio/media backup; a genuine new production Reel remains blocked until the original voice settings or an actually reviewed matching voice recording and relevant licensed media are available. The renderer cannot invent those missing assets. Zero additional spend.

December 19 test status: original 15 unit tests and 8 evidence-first tests passed (23 total); HyperFrames lint returned no errors, with structural advisories. End-to-end local browser validation/render was blocked by missing Chromium executable on the isolated host. Run the evidence integration fixture on the founder’s working browser installation before live production; the fixture is marked non-publishable and contains only artificial test assets. No actual media has been certified by this test.

**December 19 follow-up:** Chromium was recovered from the installed local toolchain; the evidence-first integration now passes the full browser, strict layout, 1080×1920/30 FPS H.264/AAC render and decode checks (20.2-second fixture). Citation stacking and bounds were corrected. All 23 unit tests pass. This technical fixture uses test assets and a tone, and is never suitable for publication. Real-footage drafts still require independent listening and factual/media review; automated transcription is not proof of narration quality.
