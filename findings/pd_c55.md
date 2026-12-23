Checked on main e0abca6 (Linux, Ubuntu 24.04): `java-package` is still only a note (`java-package is not checked`), and now there is also a false green with a valid value.

- `java-package: jre` (setup-java@v5, temurin 21): GitHub installs the JRE, so `"$JAVA_HOME/bin/javac" A.java` fails with exit code 127. lci gives a JDK and the job is green.
- `java-package: sdk` (no such package type): GitHub fails the step (`No matching version found for SemVer '21'. ... Package type: sdk`). lci is green.

GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/51242990744, fixture `pd-min-javajre`. In lci: exit 0, no gap. lci 5b2d0a9 gives the same result.
Since ADR 0171 lci downloads the Temurin JDK itself (`internal/toolcache/java.go`, always `image_type=jdk`), so it could ask for `image_type=jre`, or fail for a package type that is not known.

Reproduce: `python3 harness/linux_host.py all pd-min-javajre` in a clone of https://github.com/sankalphs/lci-difftest.
