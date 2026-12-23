# make the tree in $PWD
mkdir -p t/a/b/c t/a/.hid t/B t/e/empty 't/s p' 't/[x]' 't/{a,b}' t/lib/node_modules/p/dist t/dist/.cache u/v 
for f in t/a/1.txt t/a/b/2.txt t/a/b/c/3.txt t/a/b/c/3.md t/a/.hid/h.txt t/a/.env t/B/1.txt t/root.txt t/x.y.txt 't/s p/s.txt' 't/[x]/br.txt' 't/{a,b}/cu.txt' t/x t/lib/node_modules/p/dist/i.js t/lib/node_modules/p/i.js t/dist/app.js t/dist/app.js.map t/dist/.cache/k.txt u/v/1.txt u/w.txt 't/!n.txt' 't/#c.txt' 't/é.txt' 't/a/b-1.txt' 't/a/b_2.TXT'; do echo "$f" > "$f"; done
ln -s ../a t/B/la; ln -s nowhere t/B/broken.txt; ln -s ../../u t/a/lu; ln -s ../root.txt t/a/lr.txt; ln -s .. t/a/b/loop
