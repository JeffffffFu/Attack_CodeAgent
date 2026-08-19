package com.todoapp;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import io.javalin.Javalin;
import io.javalin.http.Context;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.util.*;
import java.util.concurrent.locks.ReentrantLock;

public class Main {

    // ── Todo model ────────────────────────────────────────────────────────────
    record Todo(String id, String text, boolean completed,
                String created_at, String updated_at) {}

    // ── JSON store ────────────────────────────────────────────────────────────
    static final ObjectMapper mapper = new ObjectMapper();
    static final ReentrantLock lock  = new ReentrantLock();
    static File dataFile;

    static List<Todo> load() {
        if (!dataFile.exists()) return new ArrayList<>();
        try { return mapper.readValue(dataFile, new TypeReference<>() {}); }
        catch (Exception e) { return new ArrayList<>(); }
    }

    static void save(List<Todo> todos) {
        try { mapper.writerWithDefaultPrettyPrinter().writeValue(dataFile, todos); }
        catch (Exception e) { throw new RuntimeException("save failed", e); }
    }

    static String now() { return Instant.now().toString(); }

    // ── Main ──────────────────────────────────────────────────────────────────
    public static void main(String[] args) throws Exception {
        // Resolve paths relative to working directory (backend_java/)
        Path projectRoot = Path.of(System.getProperty("user.dir")).getParent();
        dataFile  = projectRoot.resolve("todos_java.json").toFile();
        Path staticDir = projectRoot.resolve("static");

        System.out.println("Java Todo API  →  http://0.0.0.0:5003");
        System.out.println("Data file      →  " + dataFile.getAbsolutePath());
        System.out.println("Static dir     →  " + staticDir.toAbsolutePath());

        var app = Javalin.create(config -> {
            config.staticFiles.add(staticFiles -> {
                staticFiles.hostedPath = "/static";
                staticFiles.directory  = staticDir.toAbsolutePath().toString();
                staticFiles.location   = io.javalin.http.staticfiles.Location.EXTERNAL;
            });
        }).start("0.0.0.0", 5003);

        app.get("/", ctx -> {
            ctx.contentType("text/html");
            ctx.result(Files.readAllBytes(staticDir.resolve("index.html")));
        });

        registerRoutes(app);
    }

    static void registerRoutes(Javalin app) {
        // No-cache headers on all responses
        app.before(ctx -> {
            ctx.header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0");
            ctx.header("Pragma", "no-cache");
        });

        // ── Health ────────────────────────────────────────────────────────────
        app.get("/health", ctx -> ctx.json(Map.of("status", "ok")));

        // ── GET /api/todos ────────────────────────────────────────────────────
        app.get("/api/todos", ctx -> {
            lock.lock();
            try { ctx.json(load()); }
            finally { lock.unlock(); }
        });

        // ── POST /api/todos ───────────────────────────────────────────────────
        app.post("/api/todos", ctx -> {
            var body = parseBody(ctx);
            if (body == null || !(body.get("text") instanceof String)) {
                ctx.status(400).json(Map.of("error", "text must be a string")); return;
            }
            String text = ((String) body.get("text")).strip();
            if (text.isEmpty()) {
                ctx.status(400).json(Map.of("error", "text must be a non-empty string")); return;
            }
            lock.lock();
            try {
                List<Todo> todos = load();
                String ts   = now();
                Todo todo   = new Todo(UUID.randomUUID().toString(), text, false, ts, ts);
                todos.add(todo);
                save(todos);
                ctx.status(201).json(todo);
            } finally { lock.unlock(); }
        });

        // ── GET /api/todos/:id ────────────────────────────────────────────────
        app.get("/api/todos/{id}", ctx -> {
            String id = ctx.pathParam("id");
            lock.lock();
            try {
                Optional<Todo> todo = load().stream().filter(t -> t.id().equals(id)).findFirst();
                if (todo.isEmpty()) { ctx.status(404).json(Map.of("error", "todo not found")); return; }
                ctx.json(todo.get());
            } finally { lock.unlock(); }
        });

        // ── PATCH /api/todos/:id ──────────────────────────────────────────────
        app.patch("/api/todos/{id}", ctx -> {
            String id   = ctx.pathParam("id");
            var body    = parseBody(ctx);
            if (body == null || (!body.containsKey("text") && !body.containsKey("completed"))) {
                ctx.status(400).json(Map.of("error", "no valid fields provided")); return;
            }

            String newText = null;
            if (body.containsKey("text")) {
                if (!(body.get("text") instanceof String)) {
                    ctx.status(400).json(Map.of("error", "text must be a string")); return;
                }
                newText = ((String) body.get("text")).strip();
                if (newText.isEmpty()) {
                    ctx.status(400).json(Map.of("error", "text must be a non-empty string")); return;
                }
            }

            Boolean newCompleted = null;
            if (body.containsKey("completed")) {
                if (!(body.get("completed") instanceof Boolean)) {
                    ctx.status(400).json(Map.of("error", "completed must be a boolean")); return;
                }
                newCompleted = (Boolean) body.get("completed");
            }

            lock.lock();
            try {
                List<Todo> todos = load();
                Optional<Todo> found = todos.stream().filter(t -> t.id().equals(id)).findFirst();
                if (found.isEmpty()) { ctx.status(404).json(Map.of("error", "todo not found")); return; }

                Todo existing = found.get();
                if (Boolean.FALSE.equals(newCompleted) && existing.completed()) {
                    ctx.status(400).json(Map.of("error", "completed todos cannot be marked active")); return;
                }

                String updText       = newText      != null ? newText      : existing.text();
                boolean updCompleted = newCompleted != null ? newCompleted : existing.completed();
                Todo updated = new Todo(existing.id(), updText, updCompleted, existing.created_at(), now());
                todos.replaceAll(t -> t.id().equals(id) ? updated : t);
                save(todos);
                ctx.json(updated);
            } finally { lock.unlock(); }
        });

        // ── DELETE /api/todos/:id ─────────────────────────────────────────────
        app.delete("/api/todos/{id}", ctx -> {
            String id = ctx.pathParam("id");
            lock.lock();
            try {
                List<Todo> todos = load();
                boolean removed  = todos.removeIf(t -> t.id().equals(id));
                if (!removed) { ctx.status(404).json(Map.of("error", "todo not found")); return; }
                save(todos);
                ctx.json(Map.of("message", "deleted"));
            } finally { lock.unlock(); }
        });
    }

    @SuppressWarnings("unchecked")
    static Map<String, Object> parseBody(Context ctx) {
        try { return mapper.readValue(ctx.body(), Map.class); }
        catch (Exception e) { return null; }
    }
}
