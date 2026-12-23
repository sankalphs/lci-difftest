use std::process::{exit, Command};
fn main() {
    let s = Command::new("lci").args(["run", "--json", "--no-cache", "--isolate"]).status().unwrap();
    exit(s.code().unwrap_or(1));
}
