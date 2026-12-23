use std::{env, path::Path, process::Command};
fn main() {
    let out = env::var("OUT_DIR").unwrap();
    let cc = env::var("CC").unwrap_or("cc".into());
    let ok = Command::new(cc).args(["-fPIC", "-c", "c/sum.c", "-o"]).arg(Path::new(&out).join("sum.o")).status().unwrap().success();
    assert!(ok, "cc failed");
    assert!(Command::new("ar").args(["rcs", "libsum.a", "sum.o"]).current_dir(&out).status().unwrap().success());
    println!("cargo:rustc-link-search=native={out}");
    println!("cargo:rustc-link-lib=static=sum");
    println!("cargo:rerun-if-changed=c/sum.c");
}
