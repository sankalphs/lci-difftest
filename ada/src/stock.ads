package Stock is

   type Quantity is range 0 .. 1_000;
   type Levels is array (Positive range <>) of Quantity;

   Out_Of_Stock : exception;

   function Total (L : Levels) return Natural;
   function Highest (L : Levels) return Quantity;
   function Take (From, Count : Quantity) return Quantity;

end Stock;
