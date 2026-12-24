fn total(a: u32, b: u32) -> u32 {
    a + b
}

fn main() {
    let items = vec![1u32, 2];
    let first = items;
    println!("{} {}", total(first[0], 1), items.len());
}
