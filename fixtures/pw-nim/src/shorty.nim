import std/[os, strutils, times]

const alphabet* = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

proc encode*(n: Natural): string =
  var n = n
  if n == 0: return "0"
  while n > 0:
    result.insert($alphabet[n mod 62], 0)
    n = n div 62

proc decode*(s: string): Natural =
  for c in s:
    result = result * 62 + alphabet.find(c)

proc slug*(s: string): string =
  ## BUG: keeps the dash at the end
  for c in s.toLowerAscii:
    if c in {'a'..'z', '0'..'9'}: result.add c
    elif result.len > 0 and result[^1] != '-': result.add '-'

proc day*(t: int64): string = t.fromUnix.local.format("yyyy-MM-dd")

when isMainModule:
  let a = commandLineParams()
  case (if a.len > 0: a[0] else: "")
  of "encode": echo encode(parseInt(a[1]))
  of "slug": echo slug(a[1])
  of "conf": echo getConfigDir()
  of "tmp": echo getTempDir()
  else:
    stderr.writeLine "usage: shorty encode|slug"
    quit 64
