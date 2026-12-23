defmodule Ledger.MixProject do
  use Mix.Project

  def project do
    [
      app: :ledger,
      version: "0.3.1",
      elixir: "~> 1.17",
      start_permanent: Mix.env() == :prod,
      escript: [main_module: Ledger.CLI],
      test_coverage: [summary: [threshold: 60]],
      deps: []
    ]
  end

  def application, do: [extra_applications: [:logger]]
end
