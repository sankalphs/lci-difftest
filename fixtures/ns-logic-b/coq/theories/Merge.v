Require Import List Arith Lia.
Import ListNotations.
From Ns Require Import Sorted.

Fixpoint insert (x : nat) (l : list nat) : list nat :=
  match l with
  | [] => [x]
  | y :: t => if y <=? x then x :: y :: t else y :: insert x t
  end.

Definition merge (a b : list nat) : list nat := fold_right insert b a.

Lemma insert_in x y l : In y (insert x l) -> y = x \/ In y l.
Proof.
  induction l as [|z t IH]; simpl; intros H.
  - intuition.
  - destruct (x <=? z); simpl in H; intuition.
Qed.

Lemma insert_sorted x l : sorted l -> sorted (insert x l).
Proof.
  induction l as [|z t IH]; simpl; intros H.
  - split; [intros y []|exact I].
  - destruct (x <=? z) eqn:E.
    + apply Nat.leb_le in E. simpl. split; [|exact H].
      intros y [<-|Hy]; [exact E|]. destruct H as [H _]. specialize (H y Hy). lia.
    + apply Nat.leb_gt in E. destruct H as [Hz Ht]. simpl. split; [|apply IH, Ht].
      intros y Hy. apply insert_in in Hy. destruct Hy as [->|Hy]; [lia|auto].
Qed.

Theorem merge_sorted a b : sorted b -> sorted (merge a b).
Proof. intros H. induction a; simpl; [exact H|apply insert_sorted, IHa]. Qed.

Example small : length (merge [3; 1] [2; 4; 9]) = limit.
Proof. reflexivity. Qed.
