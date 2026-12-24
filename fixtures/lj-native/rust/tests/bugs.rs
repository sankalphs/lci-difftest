#[test]
fn clipboard() {
    assert_eq!(lj_clip::copy("a").unwrap(), "A"); // xvfb-run is missing
}

#[test]
fn window() {
    use winit::platform::x11::EventLoopBuilderExtX11;
    winit::event_loop::EventLoop::builder().with_any_thread(true).build().unwrap();
}
