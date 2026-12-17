# assets/

- `demo.gif` — the animated recap shown in the main `README.md`.
- `demo-data.json` — the **fictional** data used to generate it (fake user,
  fake projects, fake colleagues, made-up numbers). It matches
  `.opencode/skills/jira-wrapped/reference/data-schema.json` and is a good
  example file if you want to preview the renderer without hooking up
  real Jira data first:

  ```sh
  python3 ../.opencode/skills/jira-wrapped/scripts/render.py --data demo-data.json --auto
  ```

- `make_demo_gif.py` — regenerates `demo.gif` from `demo-data.json` by
  driving the real renderer and recording each page as a frame. Re-run it
  whenever the ASCII art or page layout changes:

  ```sh
  pip install pillow
  python3 make_demo_gif.py
  ```
