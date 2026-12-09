# up-min-ghidx

Bracket access to github context keys with _ in another case.
- g1: `github['Event_Name']`
- g2: `github['EVENT_NAME']`
- g3: `github['event_name']`
- g4: `github['Ref_Name'] == github.ref_name`
- g5: `github['RUN_NUMBER'] == github.run_number`
- g6: `github['Event_Path'] == github.event_path`
- g7: `github['Server_URL'] == github.server_url`
- g8: `github[format('{0}', 'EVENT_NAME')]`
- g9: `github['Repository_Owner'] == github.repository_owner`
