# WaterWise GUI handoff for Claude

## Goal
Continue the professional Tkinter GUI overhaul for the WaterWise Water Usage Monitor. The user chose Aquahawk as a design reference and requested a professional color theme, then asked for tween animations where they help. Preserve existing app workflows.

## Project
- GUI entry point: `waterwise_gui.py`
- Business logic and persisted records: `main.py`
- Project folder: `(repository root)`
- Other modules include usage, target, wastage, suggestions, and authentication logic.

## Design direction
- Use the selected **AquaHawk Classic** mockup as the finalized layout reference: concise navigation, clear metric cards, and a balanced chart/progress area.
- Light mode uses turquoise and white; dark mode uses a deep blue palette. Dashboard cards have rounded corners and retain readable contrast.
- Keep the **Living Water** animated wallpaper and optional intro video as decorative assets behind the interface, with the cards visually distinct from the motion.
- Keep light and dark appearance options. Use ttkbootstrap's Flatly and Darkly themes alongside the existing Tkinter styling.
- Play a short, skippable water intro after successful login. The intro and background use local GIF assets so the app stays Tkinter based and does not need a video-player library.
- Green signals on-track status; amber marks target thresholds; red marks over-target usage.

## Implemented
- Dashboard redesign with daily usage, daily target, and wastage summaries.
- Rounded summary, chart, progress, and tips cards, with AquaHawk Classic recorded as the chosen design reference.
- Turquoise/white light palette and deep blue dark palette.
- Seven-day and thirty-day chart range controls.
- Dashed target line and recent-entry panel.
- Tweened chart bar entrance, target progress fill, and button hover color transitions.
- Horizontal navigation with Bootstrap Icons, active states, and ttkbootstrap themes.
- Local Pexels water image plus a soft-tinted, animated background GIF behind page content.
- Skip-ready opening clip shown after successful sign-in; dashboard hero also has an opt-in ripple preview.
- Asset sources and license notes are in `assets/ATTRIBUTION.md`.

## Possible asset enhancements
- Keep bundled media local and small. The live background is a low-resolution loop tinted for legibility; avoid auto-playing large videos or adding a separate player dependency.
- Preserve asset attribution and license notes in `assets/ATTRIBUTION.md` if replacing or adding images.

## User constraints
- Use Tkinter specifically.
- Keep `main.py` as the data/business-logic source; GUI changes belong in `waterwise_gui.py`.
- Do not add a VS Code MCP bridge; the user declined that route.
- The user explicitly asked to launch the GUI and run existing tests after adding animations.
- This handoff is context for the next coding assistant, not a replacement for the user's primary request.

## Verification recorded
- `python -m py_compile waterwise_gui.py` succeeded.
- `python test_database.py` succeeded after local MySQL access was allowed.
- `python -m unittest discover -s . -p 'test_*.py' -v` did not complete: importing `test_authentication.py` prompts for input and then fails while connecting to MySQL. This is an existing test-module behavior, not a GUI assertion failure.
- The app was relaunched after the palette/card update and the login screen rendered. The dashboard view should be checked after the user signs in.
- The supplied sign-in attempt was rejected, so the latest dashboard was not visually verified after login. Do not record credentials; ask the user to sign in if further visual inspection is needed.
- Computer Use was stopped by the user while dismissing the failed-login dialog. Do not make further Computer Use calls unless the user asks again.

