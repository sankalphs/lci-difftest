# the usual installer script: puts version $1 of mxtool in ~/.local/bin
mkdir -p ~/.local/bin
printf '#!/bin/sh\necho %s\n' "$1" > ~/.local/bin/mxtool.new
chmod +x ~/.local/bin/mxtool.new && mv ~/.local/bin/mxtool.new ~/.local/bin/mxtool
