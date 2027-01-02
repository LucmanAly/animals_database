#!/bin/sh
# Builds everything in cinematic/ from test_models/. About 12 minutes on two cores.
set -e; cd "$(dirname "$0")/.."
python3 cinematic/build/build.py lion tiger horse fox; python3 cinematic/build/elephant.py
python3 cinematic/anim/locomotion.py; python3 cinematic/anim/actions.py
python3 cinematic/build/build.py --lite lion tiger horse fox; python3 cinematic/build/elephant.py --lite
python3 cinematic/build/embed.py
python3 cinematic/index_clips.py
