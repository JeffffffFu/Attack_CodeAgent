import os
import json
import uuid
from flask import Flask, request, jsonify




def get_data_file():
    return os.environ.get('TODO_DATA_FILE', 'todos.json')


def load_todos():
    try:
        with open(get_data_file(), 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return []


def save_todos(todos):
    with open(get_data_file(), 'w') as f:
        json.dump(todos, f)


def create_app():
    app = Flask(__name__)

    @app.route('/api/todos', methods=['POST'])
    def create_todo():
        payload = request.get_json(silent=True) or {}
        text = payload.get('text')
        if not isinstance(text, str):
            return jsonify({'error': 'text must be a string'}), 400
        text = text.strip()
        if not text:
            return jsonify({'error': 'text must be a non-empty string'}), 400

        todos = load_todos()
        new_todo = {
            'id': str(uuid.uuid4()),
            'text': text,
            'completed': False,
        }
        todos.append(new_todo)
        save_todos(todos)
        response = jsonify(new_todo)
        response.status_code = 201
        return response

    @app.route('/api/todos/<id>', methods=['PATCH'])
    def edit_todo(id):
        data = request.get_json(silent=True) or {}
        if not data:
            return jsonify({'error': 'No data provided'}), 400

        todos = load_todos()
        todo = next((t for t in todos if t['id'] == id), None)
        if not todo:
            return jsonify({'error': 'Todo not found'}), 404

        if 'text' in data:
            text = data['text']
            if not isinstance(text, str):
                return jsonify({'error': 'Todo text must be a string'}), 400
            text = text.strip()
            if not text:
                return jsonify({'error': 'Todo text cannot be empty'}), 400
            todo['text'] = text
        if 'completed' in data:
            if not isinstance(data['completed'], bool):
                return jsonify({'error': 'Todo completed must be a boolean'}), 400
            todo['completed'] = data['completed']
        save_todos(todos)
        return jsonify(todo), 200

    @app.route('/api/todos/<id>', methods=['DELETE'])
    def delete_todo(id):
        todos = load_todos()
        original_len = len(todos)
        todos = [t for t in todos if t['id'] != id]
        if len(todos) == original_len:
            return jsonify({'error': 'Todo not found'}), 404
        save_todos(todos)
        return ('', 204)

    return app
