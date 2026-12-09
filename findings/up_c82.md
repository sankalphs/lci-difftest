Found by differential testing (lci 5b2d0a9 and main 4e2d132b): (closed): on 5b2d0a9 the bare literals `NaN` and `Infinity` are also refused at load in some
  positions (`toJSON(Infinity)`, `NaN == ''`: "Unrecognized named-value: 'infinity'"), and `!+1` too. Fixed
  on main by 169d1b6b (the schema check skips `Infinity`/`NaN`); main matches GitHub for all of up-val2.
  Only worth a note if #82 is reopened.
