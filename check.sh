#!/bin/zsh
# Compile every script and shader. Prints mistakes with their file and line.
cd "$(dirname "$0")"
/Applications/Godot.app/Contents/MacOS/Godot --headless --path . res://test/check.tscn 2>&1 | grep -A1 -E "ERROR|BAD|files," | grep -vE "^--|leaked|cleanup|Failed to load|depended|resources still" | head -${1:-60}
