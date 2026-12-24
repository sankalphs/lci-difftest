#[tokio::main]
async fn main() {
    let port = std::env::var("PORT").unwrap_or("3000".into());
    let l = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await.unwrap();
    axum::serve(l, web::app()).await.unwrap();
}
