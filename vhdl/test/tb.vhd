library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;

entity tb is
  generic (WIDTH : positive := 4);
end entity;

architecture sim of tb is
  signal clk, rst, en, wrap : std_logic := '0';
  signal q : std_logic_vector(WIDTH - 1 downto 0);
  signal done : boolean := false;
begin
  dut : entity work.counter generic map (WIDTH) port map (clk, rst, en, q, wrap);
  clk <= not clk after 5 ns when not done else '0';

  process
    file vectors : text open read_mode is "test/vectors.txt";
    variable l : line;
    variable r, e, cycles, want : integer;
  begin
    while not endfile(vectors) loop
      readline(vectors, l);
      read(l, r); read(l, e); read(l, cycles); read(l, want);
      rst <= std_logic(to_unsigned(r, 1)(0));
      en <= std_logic(to_unsigned(e, 1)(0));
      for i in 1 to cycles loop
        wait until rising_edge(clk);
      end loop;
      wait until falling_edge(clk);
      assert to_integer(unsigned(q)) = want
        report "count is " & integer'image(to_integer(unsigned(q))) & ", want " & integer'image(want) severity error;
    end loop;
    report "vectors done" severity note;
    done <= true;
    wait;
  end process;
end architecture;
