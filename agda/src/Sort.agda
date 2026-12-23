module Sort where

open import Agda.Builtin.Nat
open import Agda.Builtin.List
open import Agda.Builtin.Bool

insert : Nat → List Nat → List Nat
insert x [] = x ∷ []
insert x (y ∷ ys) with x < y
... | true  = y ∷ x ∷ ys
... | false = y ∷ insert x ys

sort : List Nat → List Nat
sort [] = []
sort (x ∷ xs) = insert x (sort xs)

sum : List Nat → Nat
sum [] = 0
sum (x ∷ xs) = x + sum xs
