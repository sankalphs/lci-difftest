test_shell_command(
    name="t",
    command="curl -s --retry 20 --retry-connrefused --retry-delay 1 http://127.0.0.1:18733/ > out.txt; cat out.txt; grep -q total=5 out.txt",
    tools=["curl", "cat", "grep"],
)
