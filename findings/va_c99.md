Found by differential testing (lci 5b2d0a9): (runner-made annotations): `Failed to create step summary using 'GITHUB_STEP_SUMMARY': ...` (error
  annotation, step passes) for an unreadable, looping or dangling summary symlink; and the warning
  `Either specify an owner name or a file path in ##[remove-matcher] command. Both values cannot be set.`
  (`::remove-matcher owner=vaok::.github/m/ok.json`, step passes on both). lci makes none. Minor.
