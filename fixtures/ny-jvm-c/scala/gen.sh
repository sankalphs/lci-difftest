#!/usr/bin/env bash
set -eu
mkdir -p gen
cat > gen/BuildInfo.scala <<S
package shapes
object BuildInfo:
  val version = "$(cat version.txt)"
  val mode = "$1"
S
