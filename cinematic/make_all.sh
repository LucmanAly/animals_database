#!/bin/sh
# Builds everything in cinematic/ from test_models/. About 30 minutes on two cores.
set -e; cd "$(dirname "$0")/.."
python3 cinematic/build/build.py lion tiger horse fox bear zebra sheep cow goat; python3 cinematic/build/elephant.py
python3 cinematic/anim/locomotion.py; python3 cinematic/anim/actions.py
python3 cinematic/build/build.py --lite lion tiger horse fox bear zebra sheep cow goat; python3 cinematic/build/elephant.py --lite
python3 cinematic/build/embed.py
(cd cinematic/build && npm install --silent); sh cinematic/build/pack.sh
python3 cinematic/index_clips.py
