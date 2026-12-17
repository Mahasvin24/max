"""Exercise the WSGI boundary with fake providers and a disposable database."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('ANTHROPIC_API_KEY', 'test-placeholder')

import config
from agent import llm
from features.chat import conversations, messages
from main import create_app


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.database = patch.object(config, 'DATABASE', Path(self.directory.name) / 'test.db')
        self.database.start()
        self.app = create_app()
        self.app.testing = True
        self.client = self.app.test_client()

    def tearDown(self):
        self.database.stop()
        self.directory.cleanup()

    def test_wsgi_boot_from_another_directory_without_laya_or_worker(self):
        environment = dict(os.environ, MAX_DATABASE=str(config.DATABASE),
                           PYTHONPATH=str(Path(__file__).resolve().parents[1]))
        result = subprocess.run([sys.executable, '-c', '''
import sys
from unittest.mock import patch
with patch('asyncio.create_task', side_effect=AssertionError('web started worker')):
    from wsgi import application
assert application.test_client().get('/health').json == {'status': 'ok'}
assert 'laya' not in sys.modules
assert 'torch' not in sys.modules
assert 'worker' not in sys.modules
'''], cwd=self.directory.name, env=environment, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_chat_lock_excludes_a_separate_worker_process(self):
        from agent.turns import lock
        environment = dict(os.environ, MAX_DATABASE=str(config.DATABASE),
                           PYTHONPATH=str(Path(__file__).resolve().parents[1]))
        script = """
from agent.turns import lock
acquired = lock.acquire(blocking=False)
print(acquired)
if acquired:
    lock.release()
"""
        def attempt():
            result = subprocess.run([sys.executable, '-c', script],
                                    env=environment, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout.strip()
        with lock:
            self.assertEqual(attempt(), 'False')
        self.assertEqual(attempt(), 'True')

    def test_query_and_json_validation(self):
        for url in ('/messages?limit=101', '/messages?before_id=2&after_id=1'):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 422)
            self.assertIn('detail', response.json)
        for payload in (None, [], {}):
            response = self.client.post('/messages', json=payload)
            self.assertEqual(response.status_code, 422)
        response = self.client.post('/chat/forms/submit', data='{', content_type='application/json')
        self.assertEqual(response.status_code, 422)
        response = self.client.get('/data/overview')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get('/missing').status_code, 404)

    def test_shared_conversation_is_not_deletable(self):
        identifier = conversations.resolve()
        messages.create(identifier, 'user', 'Hello')
        self.assertEqual(self.client.get('/messages').json[0]['content'], 'Hello')
        self.assertEqual(self.client.delete('/messages').status_code, 405)
        self.assertEqual(self.client.get('/conversations').status_code, 404)

    def test_send_and_stream_persist_to_shared_timeline(self):
        chunk = 'Hello\nthere'
        with patch.object(llm, 'message', return_value=iter([chunk])):
            response = self.client.post('/messages', json={
                'content': 'Hi'}, buffered=True)
        self.assertEqual(response.mimetype, 'text/event-stream')
        self.assertEqual(response.headers['X-Accel-Buffering'], 'no')
        self.assertIn('data: Hello\ndata: there\n\n', response.text)
        self.assertIn('event: done', response.text)
        self.assertIn('event: accepted', response.text)
        self.assertEqual(messages.page(conversations.resolve())[-1]['content'], chunk)


if __name__ == '__main__':
    unittest.main()
