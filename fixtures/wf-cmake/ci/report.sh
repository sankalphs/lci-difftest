#!/bin/bash
# usage: bash ci/report.sh <key> <configure> <build> <fast> <all>
k=$1
echo "DIFF::$k.configure=$2"
echo "DIFF::$k.build=$3"
echo "DIFF::$k.fast=$4"
echo "DIFF::$k.all=$5"
cache=build/CMakeCache.txt
echo "DIFF::$k.generator=$(grep -E '^CMAKE_GENERATOR:INTERNAL=' "$cache" 2>/dev/null | cut -d= -f2)"
echo "DIFF::$k.compiler_id=$(grep -h 'set(CMAKE_C_COMPILER_ID ' build/CMakeFiles/*/CMakeCCompiler.cmake 2>/dev/null | head -1 | sed -E 's/.*"(.*)".*/\1/')"
if [ -f build/compile_commands.json ]; then echo "DIFF::$k.compile_commands=yes"; else echo "DIFF::$k.compile_commands=no"; fi
b="$RUNNER_TEMP/build.txt"
echo "DIFF::$k.warnings=$(grep -c 'warning:' "$b" 2>/dev/null)"
echo "DIFF::$k.unused_var=$(grep -c 'unused variable' "$b" 2>/dev/null)"
echo "DIFF::$k.errors=$(grep -c 'error:' "$b" 2>/dev/null)"
c="$RUNNER_TEMP/ctest.txt"
echo "DIFF::$k.ctest_summary=$(grep -Eo '[0-9]+% tests passed, [0-9]+ tests? failed out of [0-9]+' "$c" 2>/dev/null)"
echo "DIFF::$k.ctest_failed=$(grep -E '^\s+[0-9]+ - ' "$c" 2>/dev/null | sed -E 's/^ +[0-9]+ - //' | tr -s ' ' | tr '\n' ';')"
j=build/junit.xml
if [ -f "$j" ]; then
  echo "DIFF::$k.junit=$(grep -Eo '<testsuite [^>]*' "$j" | grep -Eo '(tests|failures|skipped)="[0-9]+"' | tr '\n' ' ')"
else
  echo "DIFF::$k.junit=none"
fi
exe=build/calc_cli
[ -f build/calc_cli.exe ] && exe=build/calc_cli.exe
if [ -f "$exe" ]; then
  echo "DIFF::$k.version=$("$exe" --version | tr -d '\r')"
  "$exe" --exit 7; echo "DIFF::$k.exit7=$?"
else
  echo "DIFF::$k.version=nobuild"
fi
exit 0
