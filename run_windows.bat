@echo off
REM 1) put the MJL csv at data\mjl.csv   2) set your key (do not commit it):  set OPENALEX_API_KEY=YOUR_KEY
set MJL_CSV=data\mjl.csv
python src\pipeline.py 2024-01-01
python src\checks.py seeds
python src\checks.py compliance
REM independent recall set (2 reviews + seed 1), then score it:
python src\review_refs.py data\review_refs.txt 10.3389/feduc.2025.1518728 10.3389/feduc.2024.1371955 10.1007/s10936-026-10297-y 10.1016/j.ssaho.2025.102281
python src\checks.py review data\review_refs.txt
