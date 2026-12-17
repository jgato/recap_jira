# recap_jira — Jira Wrapped

A Spotify-Wrapped-style, 5-page terminal recap of your year in Jira — built
as an [OpenCode skill](https://opencode.ai/v2/docs/skills). An AI agent
gathers fresh data for you live via the Atlassian MCP (open/closed tickets,
comments, top projects, issue types, timing patterns, and some
tongue-in-cheek awards), then renders it as colorful ASCII art.

![Jira Wrapped demo](assets/demo.gif)

*(the data above is entirely fictional)*

> 💡 This is just JQL queries and templated text — no heavy reasoning
> involved. Don't burn your tokens, use a light model ;)

## The 5 pages

1. **The Grind** — tickets opened, closed, still open, comments posted.
2. **Your Battlefields** — top projects you worked in.
3. **Shape of Your Work** — issue type breakdown (bugs vs. stories vs.
   tasks...), created vs. resolved.
4. **Timing is Everything** — busiest months/weekdays, fastest/slowest/
   average ticket resolution time.
5. **Awards & Your Jira Personality** — oldest open ticket, hottest comment
   thread you were part of, top collaborators, and a final "personality"
   title based on your numbers.

## Using it

Install for a single project by keeping it at `.opencode/skills/jira-wrapped/`
(already done in this repo), or copy the `jira-wrapped/` directory into
`~/.config/opencode/skills/` to make it available everywhere.

Then, in OpenCode, with the Atlassian MCP connected, just ask:

> Give me my Jira wrapped for this year

The agent will ask a couple of clarifying questions (time range, whose
data), pull the numbers, and print the recap.

### Running the renderer by hand

If you already have a data file matching
`.opencode/skills/jira-wrapped/reference/data-schema.json`:

```sh
python3 .opencode/skills/jira-wrapped/scripts/render.py --data your-data.json
```

Run it in a real terminal for the interactive, press-Enter-between-slides
experience; pass `--auto` to print all 5 pages straight through, or
`--no-color` for plain text.

### Output: chat or GIF

When you invoke the skill, it asks how to show the recap:

- **Show in chat (default)** — the recap text appears in the chat window.
- **Render GIF and open viewer** — the agent renders colored images, saves an
  animated GIF of all slides, and opens it in your OS image viewer. You don't
  need to run any command.

You can also pick the GIF option up front by saying so in your request, e.g.
"give me my Jira wrapped as a gif".

Under the hood the GIF option runs `scripts/render_image.py` with `--gif --open`.
You can also run it by hand:

```sh
python3 .opencode/skills/jira-wrapped/scripts/render_image.py \
  --data /tmp/opencode/jira-wrapped-<user>-<period>.json \
  --out-dir /tmp/opencode/recap-images --gif --open
```

- `--gif` writes an animated `jira-wrapped.gif` with all slides.
- `--open` opens the result in your OS image viewer (the GIF if `--gif` is
  set, otherwise the first slide).

Requirements: `pip install pillow` and DejaVu Sans Mono (on Windows, the
script uses Consolas instead). If Pillow is missing, the agent installs it.

> Images contain your real Jira data. Keep the output folder out of any
> public repository.

## License

[MIT](LICENSE)
