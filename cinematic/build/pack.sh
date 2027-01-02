#!/bin/sh
# sh cinematic/build/pack.sh [ids]   web and lite editions from the masters (models/ID.glb and _tmp/lite/ID.glb)
cd "$(dirname "$0")/.."; mkdir -p models/web models/lite
for a in ${@:-$(ls maps | sed 's/\.json//')}; do node build/compress.mjs models/$a.glb models/web/$a.glb $([ $a = elephant ] && echo q=90 qn=90) | grep MB; [ -f _tmp/lite/$a.glb ] && node build/compress.mjs _tmp/lite/$a.glb models/lite/$a.glb q=90 qn=90 | grep MB; done
for a in ${@:-$(ls maps | sed 's/\.json//')}; do [ -f _tmp/lite/$a.glb ] && node build/game.mjs _tmp/lite/$a.glb models/game/$a.glb $(case $a in fox|goat) echo sew=1 skin=36000;; esac) | grep triangles,; done; true
