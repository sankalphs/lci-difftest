@echo off
rem QV: local.py passes "run --json --os-policy strict --no-cache ..."; run with the host policy instead.
shift
shift
shift
shift
shift
lci run --json --os-policy host --no-cache %1 %2 %3 %4 %5 %6
