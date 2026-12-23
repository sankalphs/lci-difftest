module Main where

open import Agda.Builtin.Nat
open import Agda.Builtin.List
open import Agda.Builtin.Bool
open import Agda.Builtin.Equality
open import Limits
open import Sort

sorted : sort (3 ∷ 1 ∷ 2 ∷ []) ≡ 1 ∷ 2 ∷ 3 ∷ []
sorted = refl

below : (sum (sort (3 ∷ 1 ∷ 2 ∷ [])) < limit) ≡ true
below = refl
