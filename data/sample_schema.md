# Sample Feed CSV Schema — v0.1

## Required fields

| Field | Type | Description | Allowed values |
|-------|------|-------------|----------------|
| `id` | int/str | Unique row identifier | any |
| `platform` | str | Source platform | TikTok, YouTube, Instagram, X, Reddit, Substack, Other |
| `timestamp` | str (ISO-8601) | When the item was consumed/logged | e.g. `2025-01-15T14:30:00` |
| `title` | str | Title, caption, or short description | free text |
| `user_action` | str | What the user did | watched, liked, saved, shared, searched, ignored, manually_logged |
| `source_mode` | str | How the item reached the user | passive_feed, active_search, subscription, friend_share, external_link |

## Optional fields

| Field | Type | Description |
|-------|------|-------------|
| `url` | str | Link to the item |
| `creator` | str | Creator/channel/author name |
| `user_note` | str | Free-text reflection or annotation |
| `user_mood` | str | Self-tagged mood (before/after); free text or structured |
| `watch_or_read_duration` | int | Time spent in seconds |

## Notes

- `timestamp` must be ISO-8601 or a parseable datetime string.
- `platform` and `user_action` are validated against allowed values; unknown values are mapped to `Other` / `manually_logged`.
- `source_mode` is critical for agency balance calculation: `passive_feed` vs everything else.
- The ingest module will strip whitespace, normalise casing, and fill empty optionals with `None`.
