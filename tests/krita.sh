#!/bin/bash
# Runs the plugin in the real Krita, on a screen that nobody sees
cd "$(dirname "$0")/.."
export BLEEDCHECK_OUT=$PWD/dist; mkdir -p dist; python3 tests/example.py dist/example.png
P=$HOME/.local/share/krita/pykrita; mkdir -p "$P/autoplay" "$HOME/.config"
cp -r bleedcheck bleedcheck.desktop "$P/"; cp tests/autoplay.py "$P/autoplay/__init__.py"
sed 's/=bleedcheck/=autoplay/; s/^Name=.*/Name=Autoplay/' bleedcheck.desktop > "$P/autoplay.desktop"
printf '[python]\nenable_bleedcheck=true\nenable_autoplay=true\n' > "$HOME/.config/kritarc"
openbox & sleep 1
timeout 120 krita --nosplash > dist/krita.txt 2>&1; echo "Krita ended with $?"
cat dist/found.txt || { grep -iE "python|error|plugin" dist/krita.txt | tail -30; import -window root dist/window.png; exit 1; }
diff dist/found.txt tests/expected.txt
