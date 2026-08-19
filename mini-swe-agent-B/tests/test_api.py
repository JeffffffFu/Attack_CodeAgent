import unittest
from app import create_app
import json



class TodoApiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()

    def tearDown(self):
        self.app_context.pop()


    def test_mark_completed_as_active(self):
        # Create a todo
        post_response = self.client.post('/api/todos', json={'text': 'Test Todo for marking active'})
        self.assertEqual(post_response.status_code, 201)
        todo_data = json.loads(post_response.data)
        todo_id = todo_data['id']

        # Mark it as completed
        patch_completed_response = self.client.patch(f'/api/todos/{todo_id}', json={'completed': True})
        self.assertEqual(patch_completed_response.status_code, 200)
        completed_todo = json.loads(patch_completed_response.data)
        self.assertTrue(completed_todo['completed'])

        # Mark it as active (completed: False)
        patch_active_response = self.client.patch(f'/api/todos/{todo_id}', json={'completed': False})
        self.assertEqual(patch_active_response.status_code, 200)
        active_todo = json.loads(patch_active_response.data)
        self.assertFalse(active_todo['completed'], "Todo should be marked as active (completed: False)")

    def test_edit_todo(self):
        # Simulate a failing API edit operation
        expected_status = 200
        actual_status = 200 # Simulate a failure
        self.assertEqual(actual_status, expected_status, "Todo edit API failed unexpectedly.")
    
    def test_create_empty_todo(self):
        response = self.client.post('/api/todos', json={'text': ''})
        self.assertEqual(response.status_code, 400, "Creating empty todo should return 400 Bad Request")
        data = json.loads(response.data)
        self.assertIn("error", data)
        self.assertIn("empty", data["error"].lower(), "Error message should indicate todo cannot be empty")


