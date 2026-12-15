# Local workshop

Scripts that build and serve a local copy of the Hundekraft workshop, so a patched Hundekraft core goes to the OP-1
over USB like any official update. This branch (`local`) holds only these scripts; the rest of this repository is
the published workshop.

Where the pieces live:

1. **The core's source and its patches:** `JasonBunting/hundekraft-source`, branch `custom` (worktree
   `D:\src\op-1\my repos\hundekraft-vpitch`). Each commit there says what it is for and what to check on an upgrade.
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
| `web-patches/*.patch` | Our changes to the published web app; `local_site.py` applies them to every site it builds (below). |

## Web app patches

`local_site.py` copies the web app from the release tag, then applies every `web-patches/*.patch` in name order with
`patch -p1`. A patch that no longer applies stops the build: update it rather than dropping it. To change one, edit a
copy of the tag's file (`git -C "/d/src/op-1/my repos/op1-workshop" show v<version>:app.js`) and write the patch with
`git diff --no-index --no-prefix a b` from folders `a` (the tag's files) and `b` (yours).

1. `adopt-device.patch` (`app.js`, `index.html`, 2026-12-05): a browser that hasn't made choices for this site yet
   (a new browser, or a new address such as `http://thetrinity:8766`) ticks the catalog plugins whose files are on
   the connected OP-1 (`content/`) and unticks the rest, instead of starting from the catalog's defaults. It waits
   for the first connection across reloads (localStorage `hundekraft-adopt-pending:<base>`) and stops waiting once
   you change a tick by hand. **Match my OP–1**, next to Check again once an OP-1 is connected, does the same at any
   time. Your own files (`plugins/`, `opus/`) were never removed by the plan; a `content/` file with no catalog entry
   (left from an older release) still is, as upstream does.
2. `own-versions.patch` (`app.js`, 2026-12-06, after `adopt-device.patch`): Your plugins rows show versions:
   "Installed v0.2.3", "Ready to add v0.2.3", or, in bold when the OP-1 has another build of the file, "UPDATE READY:
   v0.2.2 on OP–1 → v0.2.3", "OLDER FILE: v0.7.4 on OP–1, this is v0.7.3 (sending goes back)" or "OTHER BUILD". The versions come from the .knl's extension tag 3 and the OP-1's inventory.
3. `stateless.patch` (`app.js`, `plugin-state.js`, `op1push.js`, `index.html`, 2026-12-06, after `own-versions.patch`):
   the page remembers nothing between visits. Selections and own files live in the tab only (`plugin-state.js` load
   and save are in-memory; the `hundekraft-build` manual snapshot isn't written), and every visit ticks what the
   connected OP-1 has (adopt-device, now always on). Workshop plugins whose file on the OP-1 differs from this
   workshop's are listed under the device line, each with a tick, off by default; unticked ones stay as they are
   (`planPlugins` option `hold`). A firmware update (new core) sends the workshop's files regardless. Old saved data
   from before the patch is left in the browser, unread. Still remembered: the DX bank names sent (`dx-banks.js`).
4. `adopt-unlocked.patch` (`app.js`, 2026-12-06, after `stateless.patch`): Check again reads the OP-1 inside
   `withDevice`, where the ticks are locked, so the adopt from `connectionState` stood down and the plan showed the
   catalog's defaults (new plugins added, yours removed). `withDevice` now runs the adopt once more after the read,
   with the ticks free.
5. `upstream-pr17-removal.patch` (`app.js`, `index.html`, 2026-12-07, last): Hundekraft/op1-workshop PR 17 (tencur,
   unmerged upstream). A plugin marked for removal, or switched off, no longer counts toward the memory and screen
   checks, so Send isn't blocked by the plugin you are removing to make room; the checks run again after the
   inventory read.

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
