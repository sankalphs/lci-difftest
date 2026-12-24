#!/bin/bash
echo "DIFF::tool.$1=$0 $(basename "$PWD")" | sed "s,$GITHUB_WORKSPACE,WS,g"
