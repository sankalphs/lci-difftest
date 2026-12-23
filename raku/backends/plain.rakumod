unit module NsSlug; sub slug($t) is export { $t.trim.lc.subst(' ', '-', :g) }
