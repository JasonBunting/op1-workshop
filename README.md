# Local workshop

Scripts that build and serve a local copy of the Hundekraft workshop, so a patched Hundekraft core goes to the OP-1
over USB like any official update. This branch (`local`) holds only these scripts; the rest of this repository is
the published workshop.

Where the pieces live:

1. **The core's source and its patches:** `JasonBunting/hundekraft-source`, branch `custom` (worktree
   `D:\src\hundekraft-vpitch`). Each commit there says what it is for and what to check on an upgrade.
2. **The web app and its release tags:** this repository's `main` and the `v3.*` tags fetched from `upstream`
   (`git fetch upstream --tags`). `local_site.py` reads the web app from a tag with `git show`, so no checkout is
   needed.
3. **The scripts:** here.
4. **Built sites:** `sites/<version>/`, ignored by Git. `current` is a junction to the one IIS serves.

| File | What |
| --- | --- |
| `local_site.py` | Builds a site from a core source tree (run in WSL): Hundekraft's `build.py` set-up and `release.py` steps, then the web app from a release tag. About 5 minutes. |
| `build-vp332*.sh` | The exact commands that built `sites/3.3.2-vp1` and `3.3.2-vp2`; copy one for the next site. |
| `iis-setup.ps1` | Once, as administrator: IIS site `op1-workshop` on `http://localhost:8766`, serving `current`. |
| `use-site.ps1` | Points `current` at a folder in `sites/` (default: the newest). No administrator needed. |
| `serve.ps1` | Fallback when IIS is stopped: Python's web server on the same port. |

## A new site

1. Give it a new `--version` (for example `3.3.2-vp3`) and `--id`, and list the earlier local sites in
   `--local-cores`, so an OP-1 already running one of them updates by patch.
2. Run it in WSL, then `use-site.ps1 -Site <version>`, open `http://localhost:8766` in Chrome or Edge, and use
   **Review changes**.

## On a Hundekraft upgrade

1. Pull the workshop fork's `main` (its post-merge hook imports the new source into `hundekraft-source`), and
   `git fetch upstream --tags`.
2. Rebase `custom` onto the new `hundekraft-v<version>` tag, reading each commit's caveats.
3. Build a new site with `--web-tag v<version>`.
