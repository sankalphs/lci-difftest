#!/bin/bash
trap 'echo "monitor stopped"; exit 0' INT TERM
echo "monitor started"
for i in $(seq 600); do sleep 0.1; done
