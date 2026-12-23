val root = Option.getOpt (OS.Process.getEnv "SML_ROOT", ".");
use (root ^ "/rpn.sml");
val failures = ref 0;
fun lines f = let val i = TextIO.openIn f val s = TextIO.inputAll i in TextIO.closeIn i; String.tokens (fn c => c = #"\n") s end;
fun check l =
  case String.fields (fn c => c = #"=") l of
      [e, want] =>
        let val got = case Rpn.eval e of SOME n => Int.toString n | NONE => "none"
        in if got = want then print ("ok " ^ e ^ "\n")
           else (failures := !failures + 1; print ("::error file=sml/src/rpn.sml,title=rpn::" ^ e ^ " gives " ^ got ^ ", want " ^ want ^ "\n")) end
    | _ => print ("::warning::bad case " ^ l ^ "\n");
val () = List.app check (lines "test/cases.txt");
val () = if !failures > 0 then OS.Process.exit OS.Process.failure else ();
