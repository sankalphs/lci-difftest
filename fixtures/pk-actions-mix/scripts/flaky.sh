#!/usr/bin/env bash
# Fails until the counter file has N lines.
echo x >> "$1"; n=$(wc -l < "$1"); echo "attempt $n"; [ "$n" -ge "$2" ]
