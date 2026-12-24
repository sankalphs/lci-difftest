#!/bin/bash
# started by xvfb-run: Chrome must open its window on the virtual display
google-chrome --no-sandbox --no-first-run --user-data-dir="$RUNNER_TEMP/p" 'data:text/html,<title>the report</title>' 2> chrome.log &
sleep 8
n=$(python3 windows.py)
echo "windows on the display: $n"
kill $!
[ "$n" -gt 0 ]
