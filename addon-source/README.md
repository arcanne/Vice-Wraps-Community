# Vice Wraps Extras, source

- `vice-wraps-extras.cpp`: the plugin. `build.sh` builds it with [Zig](https://ziglang.org) and the VISE headers from Vice Wraps (`VISE_HEADERS=.../source/libraries/vise`).
- `vice_wraps_extras.luau`: the menu. VISE runs it as it is.
- `decal_packs.py`: draws the decal packs. Needs Playwright, Pillow and the fonts from Vice Wraps (`VW_FONTS=.../source/editor/fonts`).
