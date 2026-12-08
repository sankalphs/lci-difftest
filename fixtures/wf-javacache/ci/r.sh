#!/bin/bash
# usage: bash ci/r.sh <key> <outcome> <cache-hit> <cache-primary-key> <path-output> <java-home-before>
k=$1
echo "DIFF::$k.outcome=$2"
echo "DIFF::$k.hit=$3"
echo "DIFF::$k.pkey=$4"
echo "DIFF::$k.maven_args=${MAVEN_ARGS-unset}"
if [ -z "$5" ]; then
  echo "DIFF::$k.java_home=nopath"
elif [ "$JAVA_HOME" = "$5" ]; then
  echo "DIFF::$k.java_home=path"
elif [ "$JAVA_HOME" = "$6" ]; then
  echo "DIFF::$k.java_home=before"
else
  echo "DIFF::$k.java_home=other"
fi
