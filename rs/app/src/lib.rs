pub fn greet(n: &str) -> String { format!("{} {n}", lr_core::GREETING) }
#[test] fn t() { assert_eq!(greet("bob"), "hello bob"); }
