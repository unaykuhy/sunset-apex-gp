# SUNSET APEX GP — Game Build Report

## Status

The racing game source and static entry files are written. Static checks passed for game JavaScript, route/variant JSON, GLB headers and declared GLB lengths; the standard entry files were verified as byte-for-byte copies of the starter. The game is currently blocked at module loading by an absent Three.js dependency described below. No browser playtest, screenshot capture, performance test, or release gate is claimed.

## Known blocking dependency

The supplied `game/vendor/three.module.min.js` imports `./three.core.min.js`, but that file is not present in the recovered project or the local workspace copies I could inspect. Importing the supplied Three.js module with Node produces `ERR_MODULE_NOT_FOUND`. No replacement was downloaded. The game cannot render until the matching Three.js 0.180.0 core module is supplied beside `three.module.min.js`.

## Run locally

With Node.js 22, run `node serve.ts` from the repository root and open `http://localhost:8080`. The server serves `game/` as local static files. The sandbox rejected binding its test server with `EPERM`, and the missing Three.js core dependency must be restored before browser startup can be tested. The game source uses only local paths for runtime data and models.

`main.ts` is copied unchanged from the starter. It resolves paths from its own module location with `fileURLToPath`, copies `game/` and `screenshots/` beside itself to `/output` (or `MAKEFUN_OUTPUT_DIR`), and writes `dossier.json`. A valid run needs one or more real PNG/JPEG screenshots in `screenshots/`; no gameplay screenshots were fabricated or supplied in this build.

## Controls

- **W / Up** — accelerate
- **S / Down** — brake and reverse
- **A / Left**, **D / Right** — steer and drift
- **Shift / Space** — nitro
- **R** — reset the buggy on the current track position
- **P / Escape** — pause or resume
- **M** — mute or unmute the synthesized engine sound
- Mouse — menu and garage buttons

## Implemented in source

The game loads the standard track, banked collision surface, environment, three full-detail selectable buggies, and three LOD buggy models for AI. The implementation includes a chase camera, three-lap race and time-trial modes, seven AI drivers with varied pace and light rubber-banding, countdown, checkpoint order, lap and sector timers, Wrong Way warning, drift-charged nitro, boost pickups, slipstream, a crest jump, bumpy-track grip and camera response, standings, results/podium, pause/reset/mute controls, edge HUD, and a heading-up minimap with moving rivals, trails, elevation tint, dynamic zoom, and a next-checkpoint marker.

## Files

- `main.ts`, `serve.ts`, `vendor/makefun-game.ts` — unchanged starter files.
- `game/index.html`, `game/src/game.js`, `game/src/style.css` — page, game systems, and interface.
- `game/vendor/` — the supplied Three.js 0.180.0 module and required addons.
- `game/assets/` — local centerline and variant JSON, standard track/environment/collision GLBs, and six buggy GLBs.

## NOT VERIFIED

- The sandbox denied binding the local test server with `EPERM`; `node serve.ts` could not be browser-tested here.
- Browser startup after the missing module is supplied, GLB rendering/materials, camera framing, controls, visual appearance, mobile layout, and offline browser execution.
- Player handling, surface raycasts, road-edge behavior, checkpoints/anti-shortcut, Wrong Way, AI pacing, lap/sector progression, pickups, drift/nitro, slipstream, crest jump, and finish classification.
- Synthesized audio and mute behavior.
- Runtime errors, browser compatibility, FPS, GPU/memory use, and loading performance.
- Authentic gameplay screenshots, `main.ts` dossier generation (which requires those screenshots), and make.fun/bounty compliance or release acceptance.
