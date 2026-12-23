#!/bin/sh
set -e
mkdir -p dist/bin dist/.meta dist/empty
if [ -f .build-cache/core.js ]; then echo "reuse cached build"; else mkdir -p .build-cache; cp packages/core/index.js .build-cache/core.js; fi
cp .build-cache/core.js dist/core.js
printf '#!/bin/sh\nexec node "$(dirname "$0")/../cli.js"\n' > dist/bin/app; chmod 755 dist/bin/app
sed 's/require("core")/require(".\/core.js")/' packages/app/cli.js > dist/cli.js; chmod 755 dist/cli.js
echo v1 > dist/.meta/build; ln -sf bin/app dist/run
