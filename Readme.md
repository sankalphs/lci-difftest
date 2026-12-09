tc-min-slotmode: a step makes tracked files read-only (chmod a-w, attrib +r, Linux chmod 555 dir / 600 file)
and renames a tracked file by case only. With --isolate the next run reuses the slot: run
`python findings/tc_tool.py all2 tc-min-slotmode` (the second lci run is compared).
