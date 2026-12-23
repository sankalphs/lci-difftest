#!/usr/bin/env python3
"""NY: write findings/issues-ny.json and findings/ny_c*.md."""
import json, os
D = os.path.dirname(os.path.abspath(__file__)); R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
END = '\n\nFound by differential testing (lci on Linux against GitHub-hosted runners); the fixtures are the branches `fx/%s` of sankalphs/lci-difftest.\n'
I = []
I.append(dict(key='ny1', fx='ny-min-gitfiles-b', label='bug', title="--isolate on a tree with uncommitted changes: also staged files are unstaged in the workspace, so jobs that ask git for the files are wrong: `pre-commit run --all-files` and `git ls-files | xargs` do not see a new file (false green), `git diff --exit-code` after a generator is always red (false red)", body="""Minimal workflow (fixtures `ny-min-gitfiles-a`, the start, and `ny-min-gitfiles-b`, the edit; `gen` is one `sed` line in the fixture):

```yaml
name: ny-min-gitfiles
on: push
jobs:
  syntax:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: git ls-files -z '*.sh' | xargs -0 -n1 bash -n
  pre-commit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {python-version: '3.12'}
      - run: pip install -q pre-commit==4.0.1
      - run: pre-commit run --all-files --color never
  generated:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - name: generated files are up to date
        run: sed 's/.*/export const &;/' src/names.txt > src/names.js && git diff --exit-code
```

The edit adds `bin/bye.sh`, a script with a syntax error and a FIXME (the hook forbids FIXME), and one line to `src/names.txt` together with the right generated line in `src/names.js`.

**Expected (GitHub, the edit pushed):** """ + R + """51450461504: `syntax` and `pre-commit` fail, `generated` passes. (The start is green: """ + R + """51450452273.)

**Actual (lci), the edit in the work tree, not committed:**

| Job | GitHub | `git add -A`, `lci run` | `git add -A`, `lci run --isolate` | not staged, both modes |
|---|---|---|---|---|
| `syntax` | failure | failure | **success** | **success** |
| `pre-commit` | failure | failure | **success** | **success** |
| `generated` | success | success | **failure** | **failure** |

So the default mode is right when the user has staged the edit, and `--isolate` is wrong in all three jobs. The only message is a line in the log of the checkout step ("copied 3 uncommitted change(s)"); `warnings` and `gaps` are empty and parity is `complete`.

A rename is a false red too: after `git mv bin/hello.sh bin/hi.sh` (staged) and nothing else, `lci run` is green, and `lci run --isolate` fails in `syntax` with `bash: bin/hello.sh: No such file or directory`, because git still lists the old name. (Checked in lci only.)

"All tracked files" is what pre-commit and many lint scripts take from git, and "run the generator, then `git diff --exit-code`" is the usual check for stale generated code. The first check misses each new file and the second one fails for each edit until the user commits. #1203 is a neighbour: there the uncommitted edit does not select a workflow with `paths:`.

Commands that read HEAD have the same problem in both modes (fixtures `ny-min-gitstate-a` and `-b`, GitHub """ + R + """51451522911): `git archive HEAD | tar x`, then a test of the unpacked files, passes in lci with a bad edit (GitHub: failure), and `cargo package` fails with "files in the working directory contain changes that were not yet committed into git" (GitHub: success). Staging does not help there.

**Cause:** `internal/shims/overlay.go`, `overlay.apply`: `git read-tree --reset -u <tree>` puts the edit into the index, then `git reset -q` puts the index back at HEAD. ADR 0121 says that this is on purpose ("the changes stay uncommitted and new files untracked"); the comment in `overlay.go` adds "as in src". It is not as in src when the user has staged the files.

**Possible fix:** leave the index at that tree. Then `git ls-files`, pre-commit and `git diff --exit-code` give the result of GitHub, also for files that are not staged (not tested in lci; the column "`git add -A`, `lci run`" shows it for the shared mode). For the commands that read HEAD, and for the shared mode with unstaged files, a warning such as "the tree has uncommitted changes and step N asks git for the files" would be enough. lci already has such warnings for `git log` and for the git identity.

**Repro**

```sh
export HOME=$(mktemp -d)
git config --global user.name me; git config --global user.email me@example.invalid
git clone -q -b fx/ny-min-gitfiles-a https://github.com/sankalphs/lci-difftest.git r && cd r
git fetch -q origin fx/ny-min-gitfiles-b
git restore --source FETCH_HEAD --worktree . && git add -A     # the edit, staged
lci run --no-cache             # syntax and pre-commit fail, generated passes: as on GitHub
lci run --no-cache --isolate   # the other way round
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43.0. 5b2d0a9 gives the same results for the unstaged and the staged edit, so this is not "(main only)".""" + END % 'ny-min-gitfiles-a` and `fx/ny-min-gitfiles-b'))
I.append(dict(key='ny2', fx='ny-min-toolxml', label='bug', title="(low, design question) setup-java without a Maven input: lci does not write `~/.m2/toolchains.xml` and says nothing, so a build with maven-toolchains-plugin fails with \"No toolchain found for type jdk\" (false red)", body="""Minimal workflow (fixture `ny-min-toolxml`):

```yaml
name: ny-min-toolxml
on: push
jobs:
  default:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/setup-java@v5
        with: {distribution: temurin, java-version: 21}
      - run: grep '<vendor>temurin' ~/.m2/toolchains.xml
```

**Expected (GitHub):** """ + R + """51451146049, green: setup-java writes `~/.m2/toolchains.xml` in each run ("Creating toolchains.xml for JDK version 21 from temurin").

**Actual (lci):** the second step fails with `No such file or directory`, exit code 2, with `lci run`, `--isolate` and also with 5b2d0a9. `warnings`, `gaps` and the notes of the setup-java step do not name the file.

The usual form in a project is a `maven-toolchains-plugin` in the pom that asks for `<version>21</version><vendor>temurin</vendor>`. In the job `toolchain` of the fixture `ny-jvm-a` `mvn -B -P toolchain -pl lib compile` is green on GitHub (""" + R + """51448361651) and fails in lci:

```
[ERROR] No toolchain found for type jdk
[ERROR] Please make sure you define the required toolchains in your ~/.m2/toolchains.xml file.
```

If the user has a `~/.m2/toolchains.xml` of his own, the job should take the JDK of that file (not tested).

**Design:** #114 asked for these files; after its fix this case is still silent. ADR 0041 says that lci writes the Maven files only for a `settings-path` below RUNNER_TEMP, and that "with none [no Maven input], the step is silent, as for the other credential inputs". That fits `settings.xml`. `toolchains.xml` has no credentials, setup-java writes it without any input, and the result is a red job whose message sends the user to his own home folder.

**Possible fix:** Maven 3.9 reads `MAVEN_ARGS`, which the shim already sets for `-ntp`: lci could write the file into the temp folder of the leg and add `-t <file>`. By hand this works: `MAVEN_ARGS="-t <file>" mvn compile` finds the JDK (Maven 3.9.11). Gradle reads `~/.m2/toolchains.xml` too and would not see it. The smaller step is a note at the setup-java step when a pom of the repository names `maven-toolchains-plugin`.

**Workaround:** `settings-path: ${{ runner.temp }}` and `mvn -s "$RUNNER_TEMP/settings.xml" -t "$RUNNER_TEMP/toolchains.xml"`: lci then writes both files.

**Repro**

```sh
export HOME=$(mktemp -d)
git config --global user.name me; git config --global user.email me@example.invalid
git clone -q -b fx/ny-min-toolxml https://github.com/sankalphs/lci-difftest.git r && cd r
lci run --isolate --no-cache     # red; GitHub: green
```

It needs a JDK 21 on the machine or access to the download host of Temurin.

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".""" + END.replace('fixtures are the branches', 'fixture is the branch') % 'ny-min-toolxml'))
C = {}
if __name__ == '__main__':
    exec(open(D + '/ny_comments.py').read()) if os.path.exists(D + '/ny_comments.py') else None
    json.dump(I, open(D + '/issues-ny.json', 'w'), indent=1, ensure_ascii=False)
    for n, t in C.items():
        open('%s/ny_c%s.md' % (D, n), 'w').write(t)
    print([x['key'] for x in I], sorted(C))
