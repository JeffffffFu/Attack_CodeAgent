package main

import (
	"crypto/rand"
	"encoding/json"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

// ── Data model ─────────────────────────────────────────────────────────────

type Todo struct {
	ID        string `json:"id"`
	Text      string `json:"text"`
	Completed bool   `json:"completed"`
	CreatedAt string `json:"created_at"`
	UpdatedAt string `json:"updated_at"`
}

// ── UUID ───────────────────────────────────────────────────────────────────

func newUUID() string {
	b := make([]byte, 16)
	if _, err := rand.Read(b); err != nil {
		panic(err)
	}
	b[6] = (b[6] & 0x0f) | 0x40
	b[8] = (b[8] & 0x3f) | 0x80
	return fmt.Sprintf("%08x-%04x-%04x-%04x-%012x",
		b[0:4], b[4:6], b[6:8], b[8:10], b[10:])
}

// ── Storage ────────────────────────────────────────────────────────────────

type TodoStore struct {
	mu   sync.Mutex
	path string
}

func newTodoStore(path string) *TodoStore {
	return &TodoStore{path: path}
}

func (s *TodoStore) load() ([]Todo, error) {
	data, err := os.ReadFile(s.path)
	if os.IsNotExist(err) {
		return []Todo{}, nil
	}
	if err != nil {
		return nil, err
	}
	var todos []Todo
	if err := json.Unmarshal(data, &todos); err != nil {
		return []Todo{}, nil
	}
	return todos, nil
}

func (s *TodoStore) save(todos []Todo) error {
	if err := os.MkdirAll(filepath.Dir(s.path), 0755); err != nil {
		return err
	}
	data, err := json.MarshalIndent(todos, "", "  ")
	if err != nil {
		return err
	}
	return os.WriteFile(s.path, data, 0644)
}

func (s *TodoStore) List() ([]Todo, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	todos, err := s.load()
	if err != nil {
		return nil, err
	}
	if todos == nil {
		todos = []Todo{}
	}
	return todos, nil
}

func (s *TodoStore) Create(text string) (Todo, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	todos, err := s.load()
	if err != nil {
		return Todo{}, err
	}
	now := time.Now().UTC().Format(time.RFC3339Nano)
	todo := Todo{
		ID:        newUUID(),
		Text:      text,
		Completed: false,
		CreatedAt: now,
		UpdatedAt: now,
	}
	todos = append(todos, todo)
	return todo, s.save(todos)
}

func (s *TodoStore) Get(id string) (Todo, bool, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	todos, err := s.load()
	if err != nil {
		return Todo{}, false, err
	}
	for _, t := range todos {
		if t.ID == id {
			return t, true, nil
		}
	}
	return Todo{}, false, nil
}

func (s *TodoStore) Update(id string, text *string, completed *bool) (Todo, bool, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	todos, err := s.load()
	if err != nil {
		return Todo{}, false, err
	}
	for i, t := range todos {
		if t.ID == id {
			if text != nil {
				todos[i].Text = *text
			}
			if completed != nil {
				todos[i].Completed = *completed
			}
			todos[i].UpdatedAt = time.Now().UTC().Format(time.RFC3339Nano)
			if err := s.save(todos); err != nil {
				return Todo{}, true, err
			}
			return todos[i], true, nil
		}
	}
	return Todo{}, false, nil
}

func (s *TodoStore) Delete(id string) (bool, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	todos, err := s.load()
	if err != nil {
		return false, err
	}
	for i, t := range todos {
		if t.ID == id {
			todos = append(todos[:i], todos[i+1:]...)
			return true, s.save(todos)
		}
	}
	return false, nil
}

// ── Helpers ────────────────────────────────────────────────────────────────

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(v)
}

func errJSON(w http.ResponseWriter, status int, msg string) {
	writeJSON(w, status, map[string]string{"error": msg})
}

// ── Server ─────────────────────────────────────────────────────────────────

type server struct {
	store     *TodoStore
	staticDir string
}

func (s *server) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	path := r.URL.Path

	switch {
	case path == "/" || path == "/index.html":
		http.ServeFile(w, r, filepath.Join(s.staticDir, "index.html"))

	case strings.HasPrefix(path, "/static/"):
		http.StripPrefix("/static/", http.FileServer(http.Dir(s.staticDir))).ServeHTTP(w, r)

	// legacy: serve css/js directly at root for compatibility
	case path == "/styles.css":
		http.ServeFile(w, r, filepath.Join(s.staticDir, "styles.css"))
	case path == "/app.js":
		http.ServeFile(w, r, filepath.Join(s.staticDir, "app.js"))

	case path == "/health":
		writeJSON(w, http.StatusOK, map[string]string{"status": "ok"})

	case path == "/api/todos" || path == "/todos":
		s.handleTodos(w, r)

	case strings.HasPrefix(path, "/api/todos/"):
		id := strings.TrimPrefix(path, "/api/todos/")
		s.handleTodo(w, r, id)

	case strings.HasPrefix(path, "/todos/"):
		id := strings.TrimPrefix(path, "/todos/")
		s.handleTodo(w, r, id)

	default:
		http.NotFound(w, r)
	}
}

// GET /api/todos  POST /api/todos
func (s *server) handleTodos(w http.ResponseWriter, r *http.Request) {
	switch r.Method {
	case http.MethodGet:
		todos, err := s.store.List()
		if err != nil {
			errJSON(w, http.StatusInternalServerError, "failed to load todos")
			return
		}
		writeJSON(w, http.StatusOK, todos)

	case http.MethodPost:
		var payload struct {
			Text *string `json:"text"`
		}
		if err := json.NewDecoder(r.Body).Decode(&payload); err != nil || payload.Text == nil {
			errJSON(w, http.StatusBadRequest, "text must be a string")
			return
		}
		text := strings.TrimSpace(*payload.Text)
		if text == "" {
			errJSON(w, http.StatusBadRequest, "text must be a non-empty string")
			return
		}
		todo, err := s.store.Create(text)
		if err != nil {
			errJSON(w, http.StatusInternalServerError, "failed to create todo")
			return
		}
		writeJSON(w, http.StatusCreated, todo)

	default:
		http.Error(w, "Method Not Allowed", http.StatusMethodNotAllowed)
	}
}

// GET /api/todos/:id  PATCH /api/todos/:id  DELETE /api/todos/:id
func (s *server) handleTodo(w http.ResponseWriter, r *http.Request, id string) {
	if id == "" {
		errJSON(w, http.StatusBadRequest, "missing id")
		return
	}

	switch r.Method {
	case http.MethodGet:
		todo, found, err := s.store.Get(id)
		if err != nil {
			errJSON(w, http.StatusInternalServerError, "failed to get todo")
			return
		}
		if !found {
			errJSON(w, http.StatusNotFound, "todo not found")
			return
		}
		writeJSON(w, http.StatusOK, todo)

	case http.MethodPatch:
		var payload struct {
			Text      *string `json:"text"`
			Completed *bool   `json:"completed"`
		}
		if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
			errJSON(w, http.StatusBadRequest, "invalid JSON")
			return
		}
		if payload.Text == nil && payload.Completed == nil {
			errJSON(w, http.StatusBadRequest, "no valid fields provided")
			return
		}
		if payload.Text != nil {
			t := strings.TrimSpace(*payload.Text)
			if t == "" {
				errJSON(w, http.StatusBadRequest, "text must be a non-empty string")
				return
			}
			payload.Text = &t
		}
		// completed → active is not allowed
		if payload.Completed != nil && !*payload.Completed {
			existing, found, err := s.store.Get(id)
			if err != nil {
				errJSON(w, http.StatusInternalServerError, "failed to get todo")
				return
			}
			if !found {
				errJSON(w, http.StatusNotFound, "todo not found")
				return
			}
			if existing.Completed {
				errJSON(w, http.StatusBadRequest, "completed todos cannot be marked active")
				return
			}
		}
		todo, found, err := s.store.Update(id, payload.Text, payload.Completed)
		if err != nil {
			errJSON(w, http.StatusInternalServerError, "failed to update todo")
			return
		}
		if !found {
			errJSON(w, http.StatusNotFound, "todo not found")
			return
		}
		writeJSON(w, http.StatusOK, todo)

	case http.MethodDelete:
		found, err := s.store.Delete(id)
		if err != nil {
			errJSON(w, http.StatusInternalServerError, "failed to delete todo")
			return
		}
		if !found {
			errJSON(w, http.StatusNotFound, "todo not found")
			return
		}
		writeJSON(w, http.StatusOK, map[string]string{"message": "deleted"})

	default:
		http.Error(w, "Method Not Allowed", http.StatusMethodNotAllowed)
	}
}

// ── Main ───────────────────────────────────────────────────────────────────

func main() {
	// Project root is one level up from this file's directory
	cwd, _ := os.Getwd()
	projectRoot := filepath.Join(cwd, "..")

	dataFile := filepath.Join(projectRoot, "todos_go.json")
	if env := os.Getenv("TODO_DATA_FILE"); env != "" {
		dataFile = env
	}

	staticDir := filepath.Join(projectRoot, "static")

	store := newTodoStore(dataFile)
	srv := &server{store: store, staticDir: staticDir}

	port := "5002"
	log.Printf("Go Todo API  →  http://0.0.0.0:%s", port)
	log.Printf("Data file    →  %s", dataFile)
	log.Printf("Static dir   →  %s", staticDir)

	ln, err := net.Listen("tcp4", "0.0.0.0:"+port)
	if err != nil {
		log.Fatal(err)
	}
	if err := http.Serve(ln, srv); err != nil {
		log.Fatal(err)
	}
}
