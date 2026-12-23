unit module NsSlug; sub slug($t) is export { $t.lc.subst(' ', '-', :g) }   # planted bug: no trim
