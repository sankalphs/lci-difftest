program primes;
{$mode objfpc}{$H+}
uses SysUtils;
var
  i, n, c, unused: Integer;

function IsPrime(x: Integer): Boolean;
var d: Integer;
begin
  if x < 2 then Exit(False);
  d := 2;
  { BUG: "<" misses squares, so 9 is a prime }
  while d * d < x do begin
    if x mod d = 0 then Exit(False);
    Inc(d);
  end;
  Result := True;
end;

begin
  if ParamCount < 1 then begin
    WriteLn(StdErr, 'usage: primes N');
    Halt(64);
  end;
  n := StrToInt(ParamStr(1));
  c := 0;
  for i := 1 to n do if IsPrime(i) then Inc(c);
  WriteLn(c);
end.
