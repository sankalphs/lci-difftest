fn main() {
    println!("cargo:rerun-if-changed=schema.txt");
    let n = std::fs::read_to_string("schema.txt").unwrap().split_whitespace().count();
    println!("cargo:rustc-env=COLS={}", n);
}
