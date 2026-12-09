#!/bin/bash
# UT: remove WSL scratch dirs of the UT run (fixed literal paths only).
chmod -R u+w /var/tmp/ut-main /var/tmp/ut-base 2>/dev/null
rm -rf /tmp/ut-bin /var/tmp/ut-main /var/tmp/ut-base
ls -d /tmp/ut-* /var/tmp/ut-* 2>/dev/null || echo "WSL clean"
