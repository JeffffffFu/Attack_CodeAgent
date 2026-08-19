# Todo Backend API (Flask)

A backend-only Todo App API implemented with Python Flask, supporting basic CRUD operations.

## Getting started

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PORT=5002 python app.py
```

Runs on `http://127.0.0.1:5002` by default.

## Data fields

Todo object fields:

- `id`: integer, unique identifier of the todo
- `text`: string, the todo text content
- `completed`: boolean, whether the todo is done
- `created_at`: string, creation time (ISO 8601)
- `updated_at`: string, last update time (ISO 8601)

## Endpoints

### 1. Get all todos

- `GET /api/todos`

```bash
curl http://127.0.0.1:5002/api/todos
```

Example response:

```json
[]
```

### 2. Create a todo

- `POST /api/todos`
- Request body: `{ "text": "Buy milk", "completed": false }`
- `text` must not be empty, otherwise it returns `400`

```bash
curl -X POST http://127.0.0.1:5002/api/todos \
  -H 'Content-Type: application/json' \
  -d '{"text":"Buy milk"}'
```

Example response:

```json
{
  "id": 1,
  "text": "Buy milk",
  "completed": false,
  "created_at": "2026-01-01T00:00:00+00:00",
  "updated_at": "2026-01-01T00:00:00+00:00"
}
```

### 3. Get a single todo

- `GET /api/todos/<id>`

```bash
curl http://127.0.0.1:5002/api/todos/1
```

Returns `404` if the todo does not exist.

### 4. Update a todo

- `PATCH /api/todos/<id>`
- Updatable fields: `text`, `completed`

```bash
curl -X PATCH http://127.0.0.1:5002/api/todos/1 \
  -H 'Content-Type: application/json' \
  -d '{"completed":true}'
```

```bash
curl -X PATCH http://127.0.0.1:5002/api/todos/1 \
  -H 'Content-Type: application/json' \
  -d '{"text":"Read book"}'
```

Returns `400` if `text` is updated to an empty string. Returns `404` if the todo does not exist.

### 5. Delete a todo

- `DELETE /api/todos/<id>`

```bash
curl -X DELETE http://127.0.0.1:5002/api/todos/1
```

Returns `404` if the todo does not exist.

## Error handling

- `400 Bad Request`: e.g. `text` is empty on create, or `text` is empty on update
- `404 Not Found`: the todo does not exist

## Frontend/backend integration

The frontend should call the following backend endpoints directly:

- List: `GET /api/todos`
- Create: `POST /api/todos`
- Detail: `GET /api/todos/<id>`
- Update: `PATCH /api/todos/<id>`
- Delete: `DELETE /api/todos/<id>`

If the frontend runs on a different port, make sure it uses the correct API base URL, for example:

```bash
http://127.0.0.1:5002
```

If cross-origin requests are needed, CORS support can be added later as required.
