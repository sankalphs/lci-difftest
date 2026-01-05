use std::process::Command;
fn main() {
    let o = Command::new("git").args(["describe", "--tags", "--always", "--dirty"]).output().unwrap();
    println!("cargo:rustc-env=GIT={}", String::from_utf8_lossy(&o.stdout).trim());
    println!("cargo:rerun-if-changed=../../.git/HEAD");
}
