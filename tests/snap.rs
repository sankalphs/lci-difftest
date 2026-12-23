#[test]
fn snap_new() { insta::assert_snapshot!("value"); }
#[test]
fn inline_new() { insta::assert_snapshot!("v", @""); }
#[test]
fn info() {
    let i = ci_info::get();
    println!("ci {} {:?} {:?} {:?} color {:?} {}", i.ci, i.name, i.pr, i.branch_name, supports_color::on(supports_color::Stream::Stdout).map(|c| c.has_basic), is_ci::cached());
}
