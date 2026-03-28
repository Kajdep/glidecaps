# GlideCaps

## Product Summary

GlideCaps is a Windows desktop app for adding styled text overlays and captions to videos and shorts.

It should help users:

- generate captions from speech
- edit caption timing and wording
- apply branded subtitle styles
- place text safely for vertical, square, or landscape outputs
- export final captioned MP4s locally

The product should feel like part of the same Glide family as GlideBlend, GlideConvert, GlideLooper, GlidePrep, and GlideShorts.

## Positioning

Core promise:

`Turn spoken video into clean, readable, platform-ready captions fast.`

This should not try to become a full motion graphics editor. It is a focused text-on-video tool.

## Best Use Cases

- adding captions to social clips
- subtitling talking-head videos
- burning in text for Shorts, Reels, TikTok, and YouTube
- adding headline text, hooks, labels, and callouts
- quickly styling captions across multiple exports

## Product Shape

The workflow should be:

`Load -> Transcribe or Add Text -> Review Timing -> Style -> Position -> Export`

## MVP Scope

### 1. Source Video

- drag/drop or file picker
- preview the loaded video in-app
- show duration, resolution, audio presence, and fps

### 2. Caption Input Modes

GlideCaps should support three input modes:

- `Auto Caption`
  - generate captions from speech
- `Import Captions`
  - load `.srt` or `.vtt`
- `Manual Text`
  - add title cards, hooks, lower-thirds, or short text blocks

### 3. Caption Editing

- editable caption list
- start/end timing controls
- split/merge caption blocks
- inline text editing
- basic preview scrubbing

### 4. Caption Styling

Built-in style presets:

- Clean
- Bold Social
- Creator Mono
- Lower Third
- Highlight Word

Style controls:

- font family
- font size
- text color
- stroke / shadow
- background pill or box
- max line width
- line count limit
- word highlight color

### 5. Placement

- bottom safe zone
- center
- top
- free positioning inside a video-safe overlay frame

### 6. Export

- export caption-burned MP4
- preserve source aspect or output to `9:16`, `1:1`, or `16:9`
- local FFmpeg-powered render

## Recommended Tech Stack

- Python 3
- `customtkinter`
- `threading`
- `subprocess`
- `ffmpeg` / `ffprobe`
- `faster-whisper` for local speech-to-text

## Transcript Strategy

For v1, the best path is local transcription, not a cloud API.

Recommended model plan:

- default: `faster-whisper base.en`
- optional lighter fallback: `tiny.en`
- optional later multilingual mode

Why:

- local workflow matches the Glide family
- avoids API keys and ongoing cost
- good enough quality for short-form captioning

## Rendering Strategy

Text rendering should be done in one of two ways:

### V1 Recommended

Generate an `.ass` subtitle file or FFmpeg drawtext chain, then burn it in with FFmpeg.

This is the most practical path for:

- styled subtitles
- deterministic exports
- packaged desktop delivery

### Later

Richer timeline overlays, animated text, and per-word motion can come later.

## UI Direction

Use the same Glide family direction:

- black background
- warm orange/gold accents
- minimal instructional clutter
- large preview-first workflow
- one strong primary action per stage

Avoid:

- giant empty panels
- repeated helper text
- file paths splashed across the screen
- over-explaining the UI

## Likely MVP Layout

### Source Section

- source preview
- load button
- video metadata

### Captions Section

- transcript/caption block list
- active caption editing panel
- transport controls

### Style Section

- preset picker
- live style preview
- placement controls

### Export Section

- export aspect
- burn-in options
- output path
- `Create Captioned Video`

## Nice-to-Have After MVP

- karaoke / per-word highlighting
- animated text entrances
- branded preset packs
- multilingual transcription
- speaker-aware caption colors
- auto hook text cards
- template system for recurring creator styles

## Risks

- local transcription speed on weaker machines
- font/render consistency across subtitle engines
- timeline editing complexity if v1 scope expands too far

## Recommendation

Keep GlideCaps focused on:

- accurate-enough local captions
- clean editing
- strong subtitle styling
- fast burn-in export

Do not add full motion graphics editing in v1.

## Immediate Next Step

When GlideShorts work is paused, scaffold GlideCaps in this folder with:

1. app shell
2. source video preview
3. transcript import / stub caption list
4. style preset panel
5. FFmpeg subtitle burn-in export path
