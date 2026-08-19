use std::{env, path::PathBuf, sync::Arc};
use todo_app_rust::{create_app, TodoStore};
use tokio::net::TcpListener;

#[tokio::main]
async fn main() {
    // Project root is one level up from this binary's working directory
    let cwd = env::current_dir().unwrap();
    let project_root = cwd.parent().unwrap_or(&cwd).to_path_buf();

    let data_file = env::var("TODO_DATA_FILE")
        .map(PathBuf::from)
        .unwrap_or_else(|_| project_root.join("todos_rust.json"));

    let static_dir = project_root.join("static");

    let store = Arc::new(TodoStore::new(data_file.clone()));
    let app = create_app(store, static_dir.clone());

    let port = "5005";
    let addr = format!("0.0.0.0:{port}");

    println!("Rust Todo API  →  http://{addr}");
    println!("Data file      →  {}", data_file.display());
    println!("Static dir     →  {}", static_dir.display());

    let listener = TcpListener::bind(&addr).await.unwrap();
    axum::serve(listener, app).await.unwrap();
}
