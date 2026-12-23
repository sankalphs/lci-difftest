import json, os, shutil, stat, sys
print("tty", [os.isatty(i) for i in range(3)], shutil.get_terminal_size())
print("stdin", stat.S_ISFIFO(os.fstat(0).st_mode), repr(sys.stdin.read()))
print("enc", sys.stdout.encoding, sys.getfilesystemencoding(), sys.flags.utf8_mode)
print("gh", {k: os.environ.get(k) for k in ("GITHUB_REF", "GITHUB_REF_NAME", "GITHUB_HEAD_REF", "GITHUB_BASE_REF", "GITHUB_REF_TYPE", "GITHUB_EVENT_NAME", "GITHUB_RUN_ATTEMPT", "GITHUB_WORKFLOW", "GITHUB_JOB", "RUNNER_OS", "RUNNER_ARCH")})
from rich.console import Console
c = Console(); print("rich", c.is_terminal, c.color_system, c.width)
c.print("[red]red[/red]")
