use std::process::Command;
fn main() {
    println!("cargo:rerun-if-changed=.git/HEAD");
    let o = Command::new("git").args(["rev-parse", "--is-inside-work-tree"]).output();
    let s = o.map(|o| String::from_utf8_lossy(&o.stdout).trim().to_string()).unwrap_or_default();
    println!("cargo:rustc-env=IN_GIT={s}");
    println!("cargo:rustc-env=CI_BUILD={}", std::env::var("CI").unwrap_or_default());
}
