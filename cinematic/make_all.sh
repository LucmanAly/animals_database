#!/bin/sh
# Builds everything in cinematic/ from test_models/. About 12 minutes on two cores.
set -e; cd "$(dirname "$0")/.."
python3 cinematic/build/build.py lion tiger horse fox; python3 cinematic/build/elephant.py
python3 cinematic/anim/locomotion.py; python3 cinematic/anim/actions.py
python3 cinematic/build/build.py --lite lion tiger horse fox; python3 cinematic/build/elephant.py --lite
python3 cinematic/build/embed.py
(cd cinematic/build && npm install --silent); mkdir -p cinematic/models/web cinematic/models/lite
for a in lion tiger elephant horse fox; do node cinematic/build/compress.mjs cinematic/models/$a.glb cinematic/models/web/$a.glb $([ $a = elephant ] && echo q=90 qn=90); node cinematic/build/compress.mjs cinematic/_tmp/lite/$a.glb cinematic/models/lite/$a.glb q=90 qn=90; done
python3 cinematic/index_clips.py
