#!/usr/bin/env bash
# export OPENALEX_API_KEY=YOUR_KEY ; place MJL csv at data/mjl.csv
export MJL_CSV=data/mjl.csv
python3 src/pipeline.py 2024-01-01 && python3 src/checks.py seeds && python3 src/checks.py compliance
python3 src/review_refs.py data/review_refs.txt 10.3389/feduc.2025.1518728 10.3389/feduc.2024.1371955 10.1007/s10936-026-10297-y 10.1016/j.ssaho.2025.102281
python3 src/checks.py review data/review_refs.txt
