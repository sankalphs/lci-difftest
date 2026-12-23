defmodule JUnit do
  use GenServer
  def init(_), do: {:ok, []}

  def handle_cast({:test_finished, t}, acc), do: {:noreply, [t | acc]}

  def handle_cast({:suite_finished, _}, acc) do
    dir = System.get_env("REPORT_DIR", "reports")
    File.mkdir_p!(dir)

    cases =
      acc
      |> Enum.sort_by(& &1.name)
      |> Enum.map(fn t ->
        body = if match?({:failed, _}, t.state), do: "<failure/>", else: ""
        ~s(  <testcase classname="#{inspect(t.module)}" name="#{t.name}">#{body}</testcase>\n)
      end)

    fails = Enum.count(acc, &match?({:failed, _}, &1.state))
    part = System.get_env("MIX_TEST_PARTITION", "0")

    File.write!(
      Path.join(dir, "junit-#{part}.xml"),
      ~s(<testsuite tests="#{length(acc)}" failures="#{fails}">\n#{cases}</testsuite>\n)
    )

    {:noreply, acc}
  end

  def handle_cast(_, acc), do: {:noreply, acc}
end
