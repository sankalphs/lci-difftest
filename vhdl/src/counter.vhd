library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity counter is
  generic (WIDTH : positive := 4);
  port (clk, rst, en : in std_logic; q : out std_logic_vector(WIDTH - 1 downto 0); wrap : out std_logic);
end entity;

architecture rtl of counter is
  signal n : unsigned(WIDTH - 1 downto 0) := (others => '0');
begin
  process (clk)
  begin
    if rising_edge(clk) then
      if rst = '1' then
        n <= (others => '0');
      end if;
      if en = '1' then
        n <= n + 1;
      end if;
    end if;
  end process;
  q <= std_logic_vector(n);
  wrap <= '1' when n = 2 ** WIDTH - 1 and en = '1' else '0';
end architecture;
