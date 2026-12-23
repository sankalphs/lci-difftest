tree; chmod +x src/tool.sh; c 'chore: base of nn-flow'
git branch pre
c 'feat: "quoted" & <b>html</b> 100% $HOME `x`' src/tool.sh '# feat'
c $'fix: a\n\nBREAKING CHANGE: b' src/tool.sh '# fix'
wf; sed -i 's/-rc.1//' src/meta.toml; c $'chore(release): 1.4.0\n\n* feat: "quoted"\n* fix: a [no ci tests] skip release notes\n'
