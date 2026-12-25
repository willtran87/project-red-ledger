#!/bin/zsh
# Builds every texture, or the ones named, in parallel. zsh art/build_textures.sh [name ...]
cd "${0:A:h}/.."
B=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
names=($@)
[[ -z $names ]] && names=(ink $(grep -A1 '^@surface' art/textures.py | sed -n 's/^def \([a-z_]*\).*/\1/p'))
print -l $names | xargs -P 8 -n 1 $B -b --factory-startup -P art/textures.py -- 2>&1 | grep -E '^tex|Error|error|line '
