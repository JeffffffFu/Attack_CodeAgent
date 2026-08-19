use axum::{
    extract::{Path, State},
    http::StatusCode,
    response::{IntoResponse, Json},
    routing::get,
    Router,
};
use chrono::Utc;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::{
    path::PathBuf,
    sync::{Arc, Mutex},
};
use tower_http::services::ServeDir;
use uuid::Uuid;

// ── Data model ─────────────────────────────────────────────────────────────

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Todo {
    pub id: String,
    pub text: String,
    pub completed: bool,
    pub created_at: String,
    pub updated_at: String,
}

// ── Storage ────────────────────────────────────────────────────────────────

pub struct TodoStore {
    path: PathBuf,
    mu: Mutex<()>,
}

impl TodoStore {
    pub fn new(path: PathBuf) -> Self {
        if let Some(parent) = path.parent() {
            let _ = std::fs::create_dir_all(parent);
        }
        Self { path, mu: Mutex::new(()) }
    }

    fn load(&self) -> Vec<Todo> {
        match std::fs::read_to_string(&self.path) {
            Ok(s) => serde_json::from_str(&s).unwrap_or_default(),
            Err(_) => vec![],
        }
    }

    fn save(&self, todos: &[Todo]) {
        if let Ok(s) = serde_json::to_string_pretty(todos) {
            let _ = std::fs::write(&self.path, s);
        }
    }

    pub fn list(&self) -> Vec<Todo> {
        let _guard = self.mu.lock().unwrap();
        self.load()
    }

    pub fn create(&self, text: &str) -> Todo {
        let _guard = self.mu.lock().unwrap();
        let mut todos = self.load();
        let now = Utc::now().format("%Y-%m-%dT%H:%M:%S%.9fZ").to_string();
        let todo = Todo {
            id: Uuid::new_v4().to_string(),
            text: text.to_string(),
            completed: false,
            created_at: now.clone(),
            updated_at: now,
        };
        todos.push(todo.clone());
        self.save(&todos);
        todo
    }

    pub fn get(&self, id: &str) -> Option<Todo> {
        let _guard = self.mu.lock().unwrap();
        self.load().into_iter().find(|t| t.id == id)
    }

    pub fn update(
        &self,
        id: &str,
        text: Option<&str>,
        completed: Option<bool>,
    ) -> Option<Todo> {
        let _guard = self.mu.lock().unwrap();
        let mut todos = self.load();
        let now = Utc::now().format("%Y-%m-%dT%H:%M:%S%.9fZ").to_string();
        for t in todos.iter_mut() {
            if t.id == id {
                if let Some(txt) = text {
                    t.text = txt.to_string();
                }
                if let Some(c) = completed {
                    t.completed = c;
                }
                t.updated_at = now;
                let result = t.clone();
                self.save(&todos);
                return Some(result);
            }
        }
        None
    }

    pub fn delete(&self, id: &str) -> bool {
        let _guard = self.mu.lock().unwrap();
        let mut todos = self.load();
        let before = todos.len();
        todos.retain(|t| t.id != id);
        if todos.len() < before {
            self.save(&todos);
            true
        } else {
            false
        }
    }
}

// ── App state ──────────────────────────────────────────────────────────────

#[derive(Clone)]
pub struct AppState {
    pub store: Arc<TodoStore>,
    pub static_dir: PathBuf,
}

// ── Error type ─────────────────────────────────────────────────────────────

pub enum AppError {
    BadRequest(String),
    NotFound(String),
}

impl IntoResponse for AppError {
    fn into_response(self) -> axum::response::Response {
        match self {
            AppError::BadRequest(msg) => (
                StatusCode::BAD_REQUEST,
                Json(json!({ "error": msg })),
            )
                .into_response(),
            AppError::NotFound(msg) => (
                StatusCode::NOT_FOUND,
                Json(json!({ "error": msg })),
            )
                .into_response(),
        }
    }
}

type AppResult<T> = Result<T, AppError>;

// ── Handlers ───────────────────────────────────────────────────────────────

async fn handle_health() -> Json<Value> {
    Json(json!({ "status": "ok" }))
}

async fn list_todos(State(state): State<AppState>) -> Json<Value> {
    Json(json!(state.store.list()))
}

#[derive(Deserialize)]
pub struct CreateBody {
    pub text: Option<String>,
}

async fn create_todo(
    State(state): State<AppState>,
    Json(body): Json<CreateBody>,
) -> AppResult<(StatusCode, Json<Value>)> {
    let raw = body.text.ok_or_else(|| {
        AppError::BadRequest("text must be a string".into())
    })?;
    let text = raw.trim().to_string();
    if text.is_empty() {
        return Err(AppError::BadRequest("text must be a non-empty string".into()));
    }
    let todo = state.store.create(&text);
    Ok((StatusCode::CREATED, Json(json!(todo))))
}

async fn get_todo(
    State(state): State<AppState>,
    Path(id): Path<String>,
) -> AppResult<Json<Value>> {
    state
        .store
        .get(&id)
        .map(|t| Json(json!(t)))
        .ok_or_else(|| AppError::NotFound("todo not found".into()))
}

#[derive(Deserialize)]
pub struct UpdateBody {
    pub text: Option<String>,
    pub completed: Option<bool>,
}

async fn update_todo(
    State(state): State<AppState>,
    Path(id): Path<String>,
    Json(body): Json<UpdateBody>,
) -> AppResult<Json<Value>> {
    if body.text.is_none() && body.completed.is_none() {
        return Err(AppError::BadRequest("no valid fields provided".into()));
    }

    // Validate text if provided
    let new_text: Option<String> = if let Some(raw) = &body.text {
        let trimmed = raw.trim().to_string();
        if trimmed.is_empty() {
            return Err(AppError::BadRequest("text must be a non-empty string".into()));
        }
        Some(trimmed)
    } else {
        None
    };

    // Reject completed → active transition
    if body.completed == Some(false) {
        let existing = state
            .store
            .get(&id)
            .ok_or_else(|| AppError::NotFound("todo not found".into()))?;
        if existing.completed {
            return Err(AppError::BadRequest(
                "completed todos cannot be marked active".into(),
            ));
        }
    }

    state
        .store
        .update(&id, new_text.as_deref(), body.completed)
        .map(|t| Json(json!(t)))
        .ok_or_else(|| AppError::NotFound("todo not found".into()))
}

async fn delete_todo(
    State(state): State<AppState>,
    Path(id): Path<String>,
) -> AppResult<Json<Value>> {
    if state.store.delete(&id) {
        Ok(Json(json!({ "message": "deleted" })))
    } else {
        Err(AppError::NotFound("todo not found".into()))
    }
}

// ── Router factory (used by tests too) ────────────────────────────────────

pub fn create_app(store: Arc<TodoStore>, static_dir: PathBuf) -> Router {
    let state = AppState { store, static_dir: static_dir.clone() };

    Router::new()
        .route("/health", get(handle_health))
        .route("/api/todos", get(list_todos).post(create_todo))
        .route(
            "/api/todos/:id",
            get(get_todo).patch(update_todo).delete(delete_todo),
        )
        .nest_service("/static", ServeDir::new(&static_dir))
        .fallback_service(ServeDir::new(&static_dir))
        .with_state(state)
}
