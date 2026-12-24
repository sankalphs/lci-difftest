include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/gen.rs"));
#[test] fn t() { assert_eq!(GREETING, "hello"); }
