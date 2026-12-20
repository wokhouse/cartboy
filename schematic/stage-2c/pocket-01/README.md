# Pocket · 2c.01 · electrical review

[Eight sheets](Pocket.pdf) · [Editable project](Pocket.kicad_pro) · [Power and signal paths](map.html) · [Parts](parts.csv) · [Pins](pins.csv) · [Changes](delta.csv) · [Checks and limits](review.md)

Start with sheets 3, 4 and 7. The display voltage needs a decision before layout. Keep the battery and heater disconnected. This is not a fabrication package.

[![Combined power and data paths](paths.png)](map.html)

## What to check

1. The display uses eight data pins for speed. The two display tables disagree about the supply ceiling. See [the voltage comparison](review.md#display).
2. The game switch controls only the game. The two processors share a serial link, not a supply output. The indicator stays on the controller side.
3. The game draws from the battery connection. Light play can leave charging current for the cell. Heavy play can drain it with the cable attached.
4. The usb port carries data to the game processor. The host model checks the menu and recovery rules. No device firmware or updater ships here.

The design specifies 118 fitted parts and 17 bare contacts. The [game board](../../../layout/stage-2b/pocket-02/README.md) contributes 81 fitted parts. The [controller](../../../bom/stage-2a/vape-14/DESIGN_SPEC.md) contributes 34. The serial interface adds `U7`, `C33` and `C34`. It does not add a heater cutoff.

Use the root [schematic](Pocket.kicad_sch) and keep its seven child files and local libraries together. Do not open a child as a separate design.

## Replay

From the repository root:

```sh
bash schematic/stage-2c/pocket-01/verify.sh
```

The replay uses `KiCad 10.0.6`, the local bridge for symbol and pad checks, Python 3 and the offline `uv` cache for `pymupdf`. Set `KICAD_MCP_PYTHON` if the bridge interpreter differs from `~/venvs/kicad-mcp/bin/python`. The script checks source hashes and exports fresh copies in scratch. It compares all eight pages with the stored drawing. It needs both original projects. It does not run layout, connect devices or contact a supplier.
