---
name: Jira Wrapped
description: Generate a funny, Spotify-Wrapped-style terminal recap of someone's year in Jira using the Atlassian MCP. Use when the user asks for a "Jira wrapped", "Jira recap", "year in Jira", "Spotify wrapped for Jira", or a similar fun personal/team Jira summary with stats and ASCII art.
---

# Jira Wrapped

Turns real Jira activity (via the Atlassian MCP) into a 5-page, ASCII-art,
terminal "wrapped" recap — tickets opened/closed, top projects, issue-type
breakdown, timing patterns, and fun awards/personality. This skill only
covers **gathering fresh data and rendering it**; it has no cached or
hardcoded numbers, and must be re-run for each person/period.

## Workflow

### 1. Confirm scope (ask only what you don't already know)

Use the `question` tool if any of these aren't already clear from context:

- **Time period** — default suggestion: calendar year to date. Also offer
  "last 12 months" or a custom range.
- **Who** — default: the current user (`atlassianUserInfo`). This skill is
  built and tested for a single person's recap (reporter/assignee = that
  person). A specific other person is possible by resolving their
  accountId via `lookupJiraAccountId`, but is less battle-tested.
- **Jira site** — call `getAccessibleAtlassianResources` once; if there's
  exactly one, use it without asking. If several, ask which.
- **Output** — ask how to show the recap, unless the user already said
  (e.g. "gif", "images", "open it", "in chat", "text"):
  - **Show in chat (default)** — the recap text appears in the chat window.
  - **Render GIF and open viewer** — colored images, an animated GIF of all
    slides, opened in the user's OS image viewer.

Don't re-ask questions the user already answered earlier in the
conversation.

### 2. Gather the data

Read `reference/jql-cookbook.md` now — it has the exact JQL, required
`view` parameters, pagination approach, and non-obvious gotchas (e.g. why
`view: "compact"` silently drops fields you asked for, and how to count
comments when Jira has no native "commented by user" JQL clause). Follow
it precisely; it reflects lessons learned from live testing, not
guesswork.

Use Code Mode (`execute`) to run the `tools.atlasian.*` calls. Prefer
parallel calls (`Promise.all`) for independent queries, and only `return`
aggregated numbers from `execute` — never dump raw issue/comment arrays
back into the conversation.

Compute every field listed in `reference/data-schema.json`.

### 3. Write the data file

Write a JSON file matching `reference/data-schema.json` exactly (same key
names and shapes) to a temp path, e.g.
`/tmp/opencode/jira-wrapped-<user>-<period>.json`. Use real computed
numbers — delete the schema's `_comment` placeholders, don't leave any
schema prose in the output.

### 4. Render it

Use the output chosen in step 1.

**A. Show in chat (default).** Run the text renderer with the shell tool:

```
python3 <skill-dir>/scripts/render.py --data /tmp/opencode/jira-wrapped-<user>-<period>.json --auto --no-color
```

(`<skill-dir>` is this skill's base directory, shown when the skill is
loaded.) `--auto` prints all 5 pages in one go. Always use `--no-color`
here: raw ANSI color codes don't render inside a markdown code block.

A shell tool call's stdout renders as a collapsible panel that starts
collapsed, so take the captured stdout and paste it **verbatim into your
own chat reply**, wrapped in a single triple-backtick code block:

> Here's your Jira Wrapped:
>
> \`\`\`
> ...full captured stdout...
> \`\`\`

**B. Render GIF and open viewer (option).** Run the image renderer with the
shell tool:

```
python3 <skill-dir>/scripts/render_image.py --data /tmp/opencode/jira-wrapped-<user>-<period>.json --out-dir /tmp/opencode/recap-images --gif --open
```

`--gif` writes an animated GIF of all slides, and `--open` launches it in
the user's OS image viewer. Don't ask the user to run any command. If the
run fails because Pillow is missing, run `pip install pillow` and retry.
Then tell the user the GIF was opened and where the files are saved. Don't
paste the images or the recap text into the chat, since they contain real
Jira data.

If the user wants to *run the text version themselves* interactively (press
Enter between slides, in their own terminal), give them the `render.py`
command without `--auto`/`--no-color`. The script auto-detects a real TTY
there and uses color.

### 5. Offer to iterate

After showing the recap, offer obvious follow-ups: a different time range,
a teammate's recap, or tweaking which "awards" get highlighted. Re-running
means repeating steps 2–4 with new parameters — the script itself never
needs to change.

## Notes on tone

Keep the generated commentary (close rate remarks, personality title,
award names) genuinely funny and a little self-deprecating, in the spirit
of Spotify Wrapped — not corporate dashboard language. The renderer
already does this for the computed fields; if you add any extra narration
around the output, match that voice.
