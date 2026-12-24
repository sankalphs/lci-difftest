use assert_cmd::cargo::cargo_bin_cmd;

#[test]
fn greets() {
    cargo_bin_cmd!("cli").arg("Ada").assert().success().stdout("Hello Ada\n");
}

#[test]
fn usage() {
    cargo_bin_cmd!("cli").assert().code(2);
}
