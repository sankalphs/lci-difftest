fn main() {
    if cfg!(feature = "v2") {
        println!("v2");
    } else {
        println!("v1");
    }
}
