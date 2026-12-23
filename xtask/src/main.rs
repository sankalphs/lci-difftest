//! cargo xtask features | codegen [--check]
use std::{env, fs, path::PathBuf, process::exit};
fn root() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).parent().unwrap().into()
}
fn main() {
    let a: Vec<String> = env::args().skip(1).collect();
    match a.first().map(String::as_str) {
        Some("features") => {
            let t = fs::read_to_string(root().join("crates/codec/Cargo.toml")).unwrap();
            let f: Vec<String> = t.split("[features]").nth(1).unwrap().lines().filter_map(|l| l.split_once(" = ")).map(|(k, _)| k)
                .take_while(|k| *k != "workspace").filter(|k| *k != "default").map(|k| format!("\"{k}\"")).collect();
            println!("[{}]", f.join(","));
        }
        Some("codegen") => {
            let p = root().join("crates/codec/src/gen.txt");
            let want = "generated v2\n";
            if a.get(1).map(String::as_str) == Some("--check") {
                if fs::read_to_string(&p).unwrap_or_default() != want {
                    eprintln!("error: {} is stale", p.strip_prefix(root()).unwrap().display());
                    exit(3);
                }
            } else {
                fs::write(p, want).unwrap();
            }
        }
        _ => exit(64),
    }
}
