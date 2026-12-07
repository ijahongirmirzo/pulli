#!/bin/bash
# Starts the real app on its simulated phone, with its own home folder: nothing it copies or
# remembers touches the real Pulli or the real Downloads folder.
cd "$(dirname "$0")/../.."
export CFFIXED_USER_HOME=/tmp/claude/pulli-home
mkdir -p "$CFFIXED_USER_HOME/Downloads" "$CFFIXED_USER_HOME/Library/Application Support"
export PULLI_MOCK_CUE=/tmp/claude/pulli-cue
export PULLI_MOCK_NAME=myGalaxy
exec build/Pulli.app/Contents/MacOS/Pulli --mock -introShown YES -AppleLocale en_US -AppleLanguages '("en")'
