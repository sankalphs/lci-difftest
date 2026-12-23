use std::process::Command;
#[test]
fn panics_with_101() {
    let s = Command::new(env!("CARGO_BIN_EXE_app")).arg("panic").status().unwrap();
    assert_eq!(s.code(), Some(101));
}
