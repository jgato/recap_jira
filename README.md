# recap_jira — Jira Wrapped

A Spotify-Wrapped-style, 5-page terminal recap of your year in Jira — built
as an [OpenCode skill](https://opencode.ai/v2/docs/skills), not a static
script. An AI agent gathers fresh data for you live via the Atlassian MCP
(open/closed tickets, comments, top projects, issue types, timing patterns,
and some tongue-in-cheek awards), then renders it as colorful ASCII art.

```
                      ___________________
                     /                   \
                    |   *  J I R A  *     |
                    |      W R A P P E D  |
                    |   ___________       |
                     \__|_|_|_|_|_|_|____/
                        |_|_|_|_|_|_|

                     Your Name's 2026 in Jira
```

## Why a skill, not a script

The numbers are different for every person and every period, so there's
nothing to hardcode. The skill (`.opencode/skills/jira-wrapped/`) teaches an
agent:

1. What to ask you (time range, scope, Jira site).
2. The exact JQL + Atlassian MCP calls to compute every stat — including
   several non-obvious gotchas (`view` filtering fields you asked for,
   comment-list truncation, no native "commented by user" JQL clause) —
   documented in `reference/jql-cookbook.md`.
3. The JSON shape to assemble the results into (`reference/data-schema.json`).
4. How to render that JSON into the final recap with `scripts/render.py`.

Only `scripts/render.py` is static. Everything else is computed fresh each
run.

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

## License

[MIT](LICENSE)
