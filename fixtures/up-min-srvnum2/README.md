# up-min-srvnum2

Job if: (server) vs step (runner) for hex/octal strings and -0.
- j01 / s01: `'0xFFFFFFFF' == -1`
- j02 / s02: `'0xFFFFFFFF' == 4294967295`
- j03 / s03: `'0x80000000' > 0`
- j05 / s05: `'0o37777777777' == -1`
- j06 / s06: `'0x100000000' == 4294967296`
- j07 / s07: `fromJSON('0xFFFFFFFF') == -1`
- j08 / s08: `-0.0 == 0`
- j09 / s09: `startsWith(format('{0}', -0.0), '-')`
- j10 / s10: `toJSON(-0.0) == '0'`
