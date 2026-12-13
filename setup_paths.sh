#!/bin/sh
# Writes the absolute path of code/sim/sumo into every Veins launch file.
# veins_launchd resolves the copied SUMO files against <basedir>, so run this
# once after unpacking the archive (or after moving it).
here=$(cd "$(dirname "$0")" && pwd)
sumo="$here/code/sim/sumo/"
for f in "$sumo"*.launchd.xml; do
  sed -i "s#<basedir path=\"[^\"]*\"/>#<basedir path=\"$sumo\"/>#" "$f"
done
echo "launch files now point to $sumo"
