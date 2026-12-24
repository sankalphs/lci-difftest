#!/bin/bash
echo "DIFF::tool.$1=$0 " | sed "s,$GITHUB_WORKSPACE,WS,g"
