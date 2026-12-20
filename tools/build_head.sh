#!/usr/bin/env bash
# Raw generated head -> assets/head/head.glb
# usage: tools/build_head.sh raw.glb   (needs: pip numpy scipy trimesh pygltflib pillow; npx @gltf-transform/cli)
set -euo pipefail
raw=${1:?raw.glb}
tmp=$(mktemp -d)
python3 "$(dirname "$0")/build_head.py" "$raw" "$tmp/soft.glb"       # prints the eye settings for scene.json
npx -y @gltf-transform/cli@4 simplify "$tmp/soft.glb" "$tmp/simple.glb" --ratio ${RATIO:-0.2} --error 0.0002
npx -y @gltf-transform/cli@4 meshopt "$tmp/simple.glb" "$(dirname "$0")/../assets/head/head.glb" --level medium
rm -rf "$tmp"
