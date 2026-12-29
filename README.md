# TideLark Viewport MCP

Catch cropped controls and overlapping touch targets in a game HUD before shipping a build. Supply design-space hitboxes and one or more screens. Get the overlap area, clipped edges and undersized targets in one local check.

Python 3.10+ · standard library · no network calls · no credentials · MIT

## Try the two-button example

Run these commands from the repository root.

```sh
python3 -B viewport.py --check < example.json
python3 -B -m unittest -v
```

On the first screen, **Boost extends four CSS pixels into the bottom inset**. It overlaps Jump by 320 square pixels. Set Jump's x to 236 and Boost's y to 700, then run again. Both layouts now pass. The changes are also covered by the test suite.

## Use in an MCP client

Launch `python3` in the checkout with arguments `-B` and `viewport.py`, using the full path to the script when your client starts elsewhere. The server uses stdio. Call `audit_game_hud` with the contents of [example.json](example.json). You can also build the included Dockerfile and run the image with interactive stdin.

| Field | Meaning |
| --- | --- |
| design | Canvas width and height before scaling |
| targets | 1–40 rectangles with unique names and top-left x, y, width and height |
| screens | 1–12 viewports in CSS pixels. Optional insets run top, right, bottom, left |
| fit | Centered contain (default), centered cover, or stretch |
| minimum | Smallest desired touch edge in CSS pixels. Default 44, adjustable |

A report is returned for every screen. Only positive intersection area counts as overlap. All sizes use the same CSS pixel scale. This tool models fixed 2D overlays on games, including PlayCanvas and WebGL scenes. It cannot infer responsive reflow, occlusion, projection of moving 3D objects or real-device input behavior. For an adaptive HUD, supply the measured boxes for each breakpoint separately. The host application controls any logs or network access outside this tool.

## Need an example for a particular HUD?

[Describe a layout problem](https://github.com/p054007089-ship-it/tidelark-viewport-mcp/issues/new?title=HUD%20layout%20example) with a small fictional example and expected behavior. If you are looking for a custom implementation, mention the platform and desired outcome. Issues are public. Leave out private work, contact details, access tokens and unpublished assets.

Built by TideLark27.
