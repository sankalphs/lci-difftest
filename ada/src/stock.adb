package body Stock is

   function Total (L : Levels) return Natural is
      Sum : Natural := 0;
   begin
      for I in L'Range loop
         declare
            Scaled : constant Quantity := L (I) * 200;
         begin
            Sum := Sum + Natural (Scaled) / 200;
         end;
      end loop;
      return Sum;
   end Total;

   function Highest (L : Levels) return Quantity is
      Best : Quantity := 0;
   begin
      for I in L'First .. L'Last loop
         if L (I) > Best then
            Best := L (I);
         end if;
      end loop;
      return Best;
   end Highest;

   function Take (From, Count : Quantity) return Quantity is
   begin
      if Count > From then
         raise Out_Of_Stock with "only" & From'Img;
      end if;
      return From - Count;
   end Take;

end Stock;
