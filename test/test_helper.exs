Code.require_file("junit.exs", __DIR__)
ExUnit.start(formatters: [ExUnit.CLIFormatter, JUnit], seed: 7)
