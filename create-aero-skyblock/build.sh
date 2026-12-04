#!/usr/bin/env bash
# Regenerates the island structures and packs the mod jar into dist/.
set -euo pipefail
cd "$(dirname "$0")"
python3 tools/gen_structures.py
mkdir -p dist
rm -f dist/create-aero-skyblock-1.2.0.jar
(cd src && zip -qr -X ../dist/create-aero-skyblock-1.2.0.jar META-INF pack.mcmeta assets data)
echo "Built dist/create-aero-skyblock-1.2.0.jar"
