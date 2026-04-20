#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLIST_SRC="$SCRIPT_DIR/com.user.bingwallpaper.plist"
PLIST_DST="$HOME/Library/LaunchAgents/com.user.bingwallpaper.plist"

chmod +x "$SCRIPT_DIR/bing_wallpaper.py"

mkdir -p "$HOME/Library/LaunchAgents"
cp "$PLIST_SRC" "$PLIST_DST"

launchctl unload "$PLIST_DST" 2>/dev/null || true
launchctl load "$PLIST_DST"

echo "installed: $PLIST_DST"
echo "running once now to verify..."
/usr/bin/python3 "$SCRIPT_DIR/bing_wallpaper.py"
echo "done. wallpapers will be saved to ~/Pictures/BingWallpapers/"
