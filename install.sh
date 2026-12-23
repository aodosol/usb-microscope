#!/bin/sh
set -eu
cd "$(dirname "$0")"
dest="$HOME/.local/share/usb-microscope"
apps="$HOME/.local/share/applications"
install -d "$dest" "$apps"
install -m 755 scope.py "$dest/scope.py"
cat > "$apps/usb-microscope.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=微觀 · USB 顯微鏡
Exec=/usr/bin/python3 "$dest/scope.py"
Icon=camera-photo
Categories=Graphics;
DESKTOP
