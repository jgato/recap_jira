# Jira Wrapped — JQL cookbook & gotchas

All calls below use the Atlassian MCP tools through Code Mode (`execute`),
primarily `tools.atlasian.searchJiraIssuesUsingJql` and
`tools.atlasian.listJiraIssueComments`. Run the independent queries in
parallel with `Promise.all` inside a single `execute` call where possible —
each `execute` invocation is a fresh sandbox with no memory of previous
calls, so gather everything you need for a given computation in one script.

Substitute `cloudId`, `accountId`, `start` (period_start) and `end`
(period_end, inclusive) throughout.

## Gotcha #1 — `view` controls which fields actually come back

`searchJiraIssuesUsingJql` and `listJiraIssueComments` default to
`view: "compact"`. **Compact silently drops fields you explicitly asked
for** if they're not in its default set — `resolutiondate`, full
`project`/`assignee`/`reporter` objects, and `comment.author.accountId` all
disappear under compact even when listed in `fields`. Always pass
`view: "evidence"` for every query in this skill. (`view: "full"` also
works but is heavier and unnecessary here.)

## Gotcha #2 — comment author `accountId` needs `view: "evidence"` too

This applies to **both** `searchJiraIssuesUsingJql` (embedded `comment`
field) and `listJiraIssueComments`. Under compact view, `comment.author`
only has `displayName` — useless for matching "is this comment by the
target user" reliably. Always request `view: "evidence"` when you need to
attribute comments to a specific accountId.

## Gotcha #3 — embedded comments on `searchJiraIssuesUsingJql` truncate

When you fetch `fields: ["comment"]` on a search, Jira embeds only the
**newest ~10 comments** per issue when the issue has more than that, and
marks it `comment.truncated: true` with `comment.total` as the real count.
For issues flagged truncated, you must do a follow-up call to
`listJiraIssueComments` (with `view: "evidence"`, `orderBy: "-created"`,
`maxResults: 100`) to see further back. Batch these follow-ups
(e.g. 10–15 concurrent `Promise.all`) rather than looping one at a time —
there can be 100+ truncated issues in a busy account.

## Gotcha #4 — dates come back as `+0000`, not `+00:00`

Jira timestamps look like `"2026-03-14T10:30+0000"`. `new Date(...)` on
that exact string is unreliable across engines. Always normalize first:

```js
function parseDate(s) {
  if (!s) return null;
  return new Date(s.replace(/([+-]\d{2})(\d{2})$/, "$1:$2"));
}
```

## Gotcha #5 — there is no native "commented by user" JQL clause

Standard Jira Cloud JQL has no `issueFunction in commented(...)` (that's a
ScriptRunner extension, usually unavailable). To approximate "comments the
user made in the period", widen the candidate issue set instead of trying
to search comments directly:

```
(assignee = currentUser() OR reporter = currentUser() OR watcher = currentUser())
AND updated >= "<start>"
```

Commenting on an issue updates it and (by default Jira notification
preferences) auto-adds the commenter as a watcher, so this set reliably
covers the vast majority of a person's commenting activity even on tickets
they neither reported nor were assigned. State this as an approximation if
the user asks — it is a recap, not an audit.

---

## The exact queries

### 1. Core counts (`grind`)

```
reporter = currentUser() AND created >= "<start>" AND created <= "<end>"
```
→ `searchResultMode: "count"` for the headline number, or fetch full issues
(`view: "evidence"`, `fields: ["summary","project","issuetype","created"]`)
if you also need the created-set breakdown for `projects` / `types_created`
/ `most_active_month` / `most_active_day` (see section 4).

```
assignee = currentUser() AND resolutiondate >= "<start>" AND resolutiondate <= "<end>"
```
→ same idea; fetch with `fields: ["summary","project","issuetype","created","resolutiondate"]`
for the resolved-set breakdown (`types_resolved`, `resolution.*`).

```
assignee = currentUser() AND statusCategory != Done
```
→ this is **not** date-bound (it's "right now"); use for `grind.open` and
for `oldest_open` (take the min `created` in this set).

Both created/resolved sets usually fit in one page (`maxResults: 100`); if
`totalCount` exceeds 100, page with `nextPageToken` until `isLast`.

### 2. Comments (`grind.comments`, `most_commented_ticket`)

Page through:
```
(assignee = currentUser() OR reporter = currentUser() OR watcher = currentUser())
AND updated >= "<start>"
```
with `fields: ["comment"]`, `view: "evidence"`, `maxResults: 100`, following
`nextPageToken` until `isLast`. For each issue:
- Track the max `comment.total` seen → `most_commented_ticket`.
- If not truncated: count embedded comments where `author.accountId ===
  myAccountId` and `created` falls within `[start, end]` → add to
  `grind.comments`, bucket into `comments_by_dow`.
- If truncated: queue the issue key for a follow-up `listJiraIssueComments`
  call (see gotcha #3), then do the same counting against the full list
  instead of the partial one (don't double count).

### 3. Projects & issue types (`projects`, `types_created`, `types_resolved`)

Derived client-side from the created-set and resolved-set fetched in step 1
— group by `fields.project.key` and `fields.issuetype.name`, sum counts,
sort descending. `projects` combines both sets (an issue can appear in
both if it was reported and resolved by the same person).

### 4. Most active month & most active day (`most_active_month`, `most_active_day`)

Both use the same "activity score" formula: **created ×3 + resolved ×5 +
comments ×1**. You already have everything needed from steps 1 and 2 — the
created-set, the resolved-set, and the per-comment dates collected while
counting comments. Don't re-query; just bucket what you already fetched by
two additional keys as you go:

- **date key** (`YYYY-MM-DD`, from the normalized date — see gotcha #4) for
  `most_active_day`.
- **month key** (`YYYY-MM`) for `most_active_month`.

For each of the three event types (issue created, issue resolved, comment
authored-in-period), bump both buckets:

```js
function bump(map, key, field) {
  if (!map[key]) map[key] = { created: 0, resolved: 0, comments: 0 };
  map[key][field]++;
}
// created issue on date d:
bump(byDate, dateKey(d), "created"); bump(byMonth, monthKey(d), "created");
// resolved issue on date d (use resolutiondate):
bump(byDate, dateKey(d), "resolved"); bump(byMonth, monthKey(d), "resolved");
// comment by the user on date d:
bump(byDate, dateKey(d), "comments"); bump(byMonth, monthKey(d), "comments");
```

Then score every bucket (`created*3 + resolved*5 + comments*1`) and take
the max for each map. Format `most_active_day.weekday` and
`most_active_month.label` from the date/month key with a manual lookup
table (`["Sunday", "Monday", ...]`, `["January", "February", ...]`) —
**`Intl` is not available** in the Code Mode sandbox, so
`Intl.DateTimeFormat` will throw.

Ties are rare at this granularity; breaking them by insertion order (first
one found) is fine for a fun recap.

The score is only a ranking mechanism to pick the winning month/day — it's
not meant to be shown to the user. The rendered page just shows the
month/day and its raw counts (opened/closed/comments), no points, no
formula. Keep `score` in the data file anyway (handy for debugging), the
renderer simply doesn't display it.

### 5. Resolution time (`resolution`)

From the resolved-set: for each issue, `days = (resolutiondate - created) /
86400000` using the normalized dates (gotcha #4). Track min (`fastest`),
max (`slowest`), and the mean (`avg_days`).

### 6. Collaborators

```
assignee = currentUser() AND (created >= "<start>" OR updated >= "<start>")
```
with `fields: ["reporter"]`, `view: "evidence"` → group by
`fields.reporter.displayName`, exclude the user themself, sort descending
→ `top_reporters_to_me`.

```
reporter = currentUser() AND created >= "<start>" AND created <= "<end>"
```
with `fields: ["assignee"]`, `view: "evidence"` → group by
`fields.assignee.displayName` (or "Unassigned" if null), exclude the user
and "Unassigned", sort descending → `top_assignees_from_me`.

---

## Performance notes

- One `execute` call per logical chunk of work (counts, comments,
  collaborators) is fine; don't try to cram everything into a single
  giant script, but do batch each chunk's internal pagination/follow-ups
  so you're not making 100+ round trips serially.
- Only return aggregated results from `execute` — never return raw issue
  or comment dumps to the conversation; it blows up context for no
  benefit. Compute inside the sandbox, `return` only the final numbers.
- `getCollaborators` (the beta Atlassian MCP tool) is worth trying first
  for the collaborators page, but it returned empty results in testing —
  don't depend on it; fall back to the manual JQL approach above.
