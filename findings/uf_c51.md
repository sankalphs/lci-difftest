Found by differential testing (lci 5b2d0a9): (closed): a `package.json` that is a JSON array (`[]`) fails in lci 5b2d0a9 (`cannot unmarshal array`);
  GitHub (`typeof [] === 'object'`) warns `Could not determine node version` and passes (j5). Main returns no
  version for an array (`versionfile.go:482`): fixed there by reading.
