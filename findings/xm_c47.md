Also for `paths` and `tags`. Fixture `xm-min-bad`.

- OS: both. Fixture: `xm-min-bad` (`on_paths`, `on_tags`, `on_tagsign`); `xm-fuzz` `p_onlyneg`, `t_onlyneg`, `t_ignneg`.
- `paths: ['!nothere/**']`: GitHub does not run it on a branch push (not refused; only `ctl` and other runs exist for the SHA, run listing of
  `fx/xm-min-bad-b1` 926914f2e5) and runs it on a tag push (paths not evaluated) https://github.com/sankalphs/lci-difftest/actions/runs/47747926235.
  lci: filter `unknown` ("has no positive pattern"), so it runs on the branch push.
- `tags: ['!nomatch']`: GitHub never runs it (tag push run listing has no `on_tags` run); lci `unknown` -> runs on the tag push.
- `tags-ignore: ['xm-min-*', '!xm-min-bad-v*']`: GitHub runs it for tag `xm-min-bad-v1` (re-include) https://github.com/sankalphs/lci-difftest/actions/runs/47747926170; lci skips ("tags-ignore: xm-min-bad-v1 is ignored").
- Cause: `filter.go:152-153`, `:213-214` (`onlyNegated` -> unknown); `filter.go:161` `MatchAny` ignores `!` in `tags-ignore`.
- Duplicate check: #47 (branches only-`!`) and #46 (`!` in branches-ignore/paths-ignore). Suggest comments on #47 (paths, tags) and #46 (tags-ignore).

### API evidence for "did not run"

Command: `gh api "repos/sankalphs/lci-difftest/actions/runs?head_sha=<sha>&per_page=100"` (collected twice, the second time after all refs were deleted; same result).

| ref | sha | total_count | workflows with a run |
|---|---|---|---|
| fx/xm-min-bad-b1 | 926914f2e5e74abdb0510b956d1bb6074496eb83 | 14 | bb_* (9, refused), bp_bangcls, bp_starplus, bp_trip, bt_starplus (refused), ctl. No `on_paths`, `on_tags`, `on_tagsign` (F5). `bp_posix` also missing (refused on the tag push and in xm-fuzz on every ref). |
| xm-min-bad-v1 | 09d8f813f6702d54053a963c5c53c08c0d239bd3 | 17 | the 13 refused files + bp_posix, ctl, on_paths, on_tagsign. No `on_tags` (F5). |
| fx/xm-min-null-b1 | 3602c1c5f0615718acac71438b0ffe1bdbd32f5b | 12 | ctl, e_* (5), n_* (6). No `s_types` (F6). |
| xm-min-null-v1 | e81176cf11f2d42dbcdc3b0c79443bd1f3a91d55 | 12 | same 12. No `s_types` (F6). |
| fx/xm-min-many-c1001 | 4aa27fb79487702f1aa56c507673c83499ee58be | 2 | ctl, m_first. No `m_paths`, `m_ign` (F8). |
| fx/xm-min-many-e3000 | 09c12a107ec74b0808a0e9a6d3442b6e11b27780 | 1 | ctl (F8). |
| fx/xm-mf1001 | 546b7fa35806149775e0d6f67946baba3377542b | 1 | ctl (F8). |

Cleanup: every fx/xm-* branch and xm-* tag is deleted (`git ls-remote origin | grep -ci xm` = 0). Run listings stay queryable by SHA.

lci version: 5b2d0a9 (Windows and WSL, same result). Compared with `lci plan --json`.
