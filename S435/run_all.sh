#!/usr/bin/env bash
set -e
ROOT=$(pwd)

# Assemble results directory
mkdir -p results

# Run both projects
bash shared/run_all.sh

# copy outputs
cp -r Project_A_BaselineNotification/results/* results/ || true
cp -r Project_B_RefactoredNotification/results/* results/ || true
cp -r shared/compare_report.md results/compare_report.md || true
echo "All done. Results are in results/" 
