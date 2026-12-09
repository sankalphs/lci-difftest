# Writes the matrix JSON outputs for ue-dmat. $1 = GITHUB_OUTPUT file.
out="$1"
o() { printf '%s=%s\n' "$1" "$2" >> "$out"; }
o emptyobj '{}'
o emptyarr '[]'
o incempty '{"include":[]}'
o keyempty '{"x":[]}'
o onlyinc '{"include":[{"a":1},{"a":2,"b":"x"}]}'
o incexc '{"v":[1,2,3],"exclude":[{"v":2}],"include":[{"v":3,"extra":"e"},{"v":9}]}'
o nested '{"cfg":[{"name":"a","arr":[1,2]},{"name":"b","obj":{"k":null}}]}'
o types '{"x":[1,true,null,"s",1.5,0,false,""]}'
o dup '{"x":[1,1,"a","a"]}'
o scalar '{"x":"a"}'
o str '"abc"'
o num '5'
o nul 'null'
o incobj '{"include":{"a":1}}'
o invalid '{"x":[1,}'
o excall '{"x":[1,2],"exclude":[{"x":1},{"x":2}]}'
o dotkey '{"a.b":[1],"c-d":["z"]}'
o incnull '{"x":[1,2],"include":[{"x":1,"y":null},{"x":2,"y":"b"}]}'
printf 'bom=\357\273\277{"x":[1]}\n' >> "$out"
printf 'ws<<EOF\n  {\n  "x" : [ 1 , 2 ]\n  }  \nEOF\n' >> "$out"
echo "DIFF::gen=done"
