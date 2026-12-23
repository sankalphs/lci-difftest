#!/bin/sh
mkdir -p gen
{ echo 'module Limits where'; echo 'open import Agda.Builtin.Nat'; echo "limit : Nat"; echo "limit = $(cat limit.txt)"; } > gen/Limits.agda
