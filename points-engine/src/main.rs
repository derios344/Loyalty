#[tokio::main]
async fn main() {
    // Por defecto solo escucha en esta máquina: el motor no tiene autenticación.
    let host = std::env::var("HOST").unwrap_or_else(|_| "127.0.0.1".to_string());
    let port = std::env::var("PORT").unwrap_or_else(|_| "8080".to_string());
    let addr = format!("{host}:{port}");

    let listener = tokio::net::TcpListener::bind(&addr)
        .await
        .expect("failed to bind address");
    println!("points-engine listening on {addr}");

    axum::serve(listener, points_engine::app())
        .await
        .expect("server error");
}