Require Import List Arith.
Import ListNotations.

Definition limit := 5.

Fixpoint sorted (l : list nat) : Prop :=
  match l with
  | [] => True
  | x :: t => (forall y, In y t -> x <= y) /\ sorted t
  end.

Lemma sorted_tail x l : sorted (x :: l) -> sorted l.
Proof. simpl. tauto. Qed.
