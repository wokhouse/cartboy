#!/usr/bin/env bash
# Render in a disposable copy with the local models. The normal checks use the archived rasters.
set -euo pipefail
for side in top bottom left angle; do
  case "$side" in
  top) opts='--side top --zoom 0.91 -w 1160 -h 1740'; file=face.png ;;
  bottom) opts='--side bottom --zoom 0.91 -w 1160 -h 1740'; file=back.png ;;
  left) opts='--side left --zoom 0.91 -w 1872 -h 1872'; file=left.png ;;
  angle) opts='--side top --rotate 324,20,14 --zoom 0.82 --quality high -w 1300 -h 1510'; file=angle.png ;;
  esac
  kicad-cli pcb render $opts --background transparent -o "$file" Pocket.kicad_pcb
done
"${KICAD_MCP_PYTHON:-$HOME/venvs/kicad-mcp/bin/python}" -B -c '
from PIL import Image
im=Image.open("left.png"); x,y,r,b=im.getchannel("A").getbbox()
assert x>0 and r<im.width and y>35 and b<im.height-35
im.crop((0,y-35,im.width,b+35)).save("left.png")'
