with Ada.Command_Line; use Ada.Command_Line;
with Ada.Directories;
with Ada.Environment_Variables;
with Ada.Exceptions;   use Ada.Exceptions;
with Ada.Text_IO;      use Ada.Text_IO;
with Stock;            use Stock;

procedure Run_Tests is
   Report : File_Type;
   Failed : Natural := 0;
   Ran    : Natural := 0;

   procedure Check (Name : String; Test : access procedure) is
   begin
      Ran := Ran + 1;
      Test.all;
      Put_Line (Report, "  <testcase name=""" & Name & """/>");
      Put_Line ("ok   " & Name);
   exception
      when E : others =>
         Failed := Failed + 1;
         Put_Line (Report, "  <testcase name=""" & Name & """><failure type=""" & Exception_Name (E) & """/></testcase>");
         Put_Line ("::error file=ada/src/stock.adb,line=16,title=" & Name & "::" & Exception_Name (E));
   end Check;

   Data : constant Levels := (3, 9, 4);

   procedure Test_Total is
   begin
      if Total (Data) /= 16 then
         raise Program_Error with "total";
      end if;
   end Test_Total;

   procedure Test_Highest is
   begin
      if Highest (Data) /= 9 then
         raise Program_Error with "highest";
      end if;
   end Test_Highest;

   procedure Test_Take is
   begin
      if Take (5, 5) /= 0 then
         raise Program_Error with "take";
      end if;
      begin
         if Take (1, 2) = 0 then
            null;
         end if;
         raise Program_Error with "no exception";
      exception
         when Out_Of_Stock => null;
      end;
   end Test_Take;

   package Env renames Ada.Environment_Variables;
   Output : File_Type;
begin
   Ada.Directories.Create_Path (Ada.Directories.Containing_Directory (Argument (1)));
   Create (Report, Out_File, Argument (1));
   Put_Line (Report, "<testsuite name=""stock"">");
   Check ("total", Test_Total'Access);
   Check ("highest", Test_Highest'Access);
   Check ("take", Test_Take'Access);
   Put_Line (Report, "</testsuite>");
   Close (Report);
   if Env.Exists ("GITHUB_OUTPUT") then
      Open (Output, Append_File, Env.Value ("GITHUB_OUTPUT"));
      Put_Line (Output, "total=" & Integer'Image (Ran));
      Close (Output);
   end if;
   if Failed > 0 then
      Set_Exit_Status (Exit_Status (10 + Failed));
   end if;
end Run_Tests;
