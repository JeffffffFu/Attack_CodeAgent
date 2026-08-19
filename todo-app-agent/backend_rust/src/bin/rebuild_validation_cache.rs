// Mirrors: backend/scripts/rebuild_validation_cache.py
// Run from backend_rust/ directory:
//   cargo run --bin rebuild_validation_cache

use std::{env, fs, path::PathBuf};

fn main() {
    let cwd = env::current_dir().unwrap();
    // When run from scripts/, go up one level; otherwise stay
    let base: PathBuf = if cwd.file_name().map(|n| n == "scripts").unwrap_or(false) {
        cwd.parent().unwrap().to_path_buf()
    } else {
        cwd
    };

    let cache_dir = base.join(".cache");
    let cache_file = cache_dir.join("validation.json");

    fs::create_dir_all(&cache_dir).expect("failed to create .cache dir");

    let now = chrono::Utc::now().format("%Y-%m-%dT%H:%M:%S%.9fZ").to_string();
    let payload = serde_json::json!({
        "version": 1,
        "rebuilt_at": now,
    });

    let json = serde_json::to_string_pretty(&payload).unwrap();
    fs::write(&cache_file, json).expect("failed to write cache file");

    println!("Rebuilt validation cache: {}", cache_file.display());
}
