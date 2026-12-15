#!/usr/bin/env bash
# One ::stop-commands:: case per call. Each set-output after a line shows whether commands were on.
o() { printf '%s\n' "::set-output name=o$1::y"; }
case "$1" in
  s1) o 0; printf '%s\n' '::stop-commands::a%25b'; o 1; printf '%s\n' '::a%25b::'; o 2; printf '%s\n' '::a%b::'; o 3 ;;
  s2) o 0; printf '%s\n' '::stop-commands::Tok%3Ax'; o 1; printf '%s\n' '::Tok%3Ax::'; o 2; printf '%s\n' '::Tok:x::'; o 3 ;;
  s3) o 0; printf '%s\n' '::stop-commands::tok3 '; o 1; printf '%s\n' '::tok3::'; o 2; printf '%s\n' '::tok3 ::'; o 3 ;;
  s4) o 0; printf '%s\n' '::stop-commands::my tok'; o 1; printf '%s\n' '::my tok::'; o 2; printf '%s\n' '::my::'; o 3 ;;
  s5) o 0; printf '%s\n' '::stop-commands::ab%0Acd'; o 1; printf '%s\n' '::ab%0Acd::'; o 2; printf '%s\n' '::ab::'; o 3 ;;
  s6) o 0; printf '%s\n' '::stop-commands::x::y'; o 1; printf '%s\n' '::x::y::'; o 2; printf '%s\n' '::x::'; o 3 ;;
  s7) o 0; printf '%s\n' '::stop-commands::k=v,z'; o 1; printf '%s\n' '::k=v,z::'; o 2; printf '%s\n' '::k::'; o 3 ;;
  s8) o 0; printf '::stop-commands::tok8\r\n'; o 1; printf '%s\n' '::tok8::'; o 2 ;;
  s9) o 0; printf '%s\n' '::stop-commands::%25'; o 1; printf '%s\n' '::%25::'; o 2; printf '%s\n' '::%::'; o 3 ;;
  s11) o 0; printf '%s\n' '::stop-commands::tok11'; o 1; printf '%s\n' '::tok11:: trailing data'; o 2 ;;
  s14) o 0; printf '%s\n' '::stop-commands name=x::tok14'; o 1; printf '%s\n' '::tok14::'; o 2 ;;
  s15) o 0; printf '%s\n' '::stop-commands::tök15'; o 1; printf '%s\n' '::TÖK15::'; o 2 ;;
  s16) o 0; printf '%s\n' '::stop-commands:: tok16'; o 1; printf '%s\n' '::tok16::'; o 2; printf '%s\n' ':: tok16::'; o 3 ;;
  s17) o 0; printf '%s\n' '::stop-commands::tok17%2C'; o 1; printf '%s\n' '::tok17,::'; o 2; printf '%s\n' '::tok17%2C::'; o 3 ;;
  s18) o 0; printf '%s\n' '::STOP-COMMANDS::tok18'; o 1; printf '%s\n' '::tok18::'; o 2 ;;
  s19) o 0; printf '%s\n' '::stop-commands::tok19'; o 1; printf '%s\n' '::stop-commands::tok19b'; o 2; printf '%s\n' '::tok19b::'; o 3; printf '%s\n' '::tok19::'; o 4 ;;
esac
exit 0
