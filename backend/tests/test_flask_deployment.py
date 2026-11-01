"""Exercise the WSGI boundary with fake providers and a disposable database."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('GROQ_API_KEY', 'test-placeholder')

import config
from agent import llm, system_one
from database import conversations, messages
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
assert 'routine_worker' not in sys.modules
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
        for url in ('/messages', '/messages?conversation_id=nope',
                    '/routines/memory?include_episodes=maybe'):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 422)
            self.assertIn('detail', response.json)
        for payload in (None, [], {'content': 'missing conversation'}):
            response = self.client.post('/messages', json=payload)
            self.assertEqual(response.status_code, 422)
        response = self.client.post('/routines/groups', data='{', content_type='application/json')
        self.assertEqual(response.status_code, 422)
        response = self.client.get('/routines/memory?include_episodes=false')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get('/missing').status_code, 404)

    def test_conversation_crud_and_unknown_chat(self):
        conversation = conversations.create('Existing')
        identifier = conversation['conversation_id']
        messages.create(identifier, 'user', 'Hello')
        self.assertEqual(self.client.get('/conversations').json['count'], 1)
        self.assertEqual(self.client.get(f'/messages?conversation_id={identifier}').json[0]['content'], 'Hello')
        self.assertEqual(self.client.delete(f'/conversations?conversation_id={identifier}').status_code, 200)
        response = self.client.post('/messages', json={'conversation': conversation, 'content': 'Hello'})
        self.assertEqual(response.status_code, 404)
        self.assertIn('detail', response.json)

    def test_new_conversation_stream_persists_and_titles(self):
        from groq.types.chat import ChatCompletionChunk
        chunk = ChatCompletionChunk(id='fake', created=0, model='fake', object='chat.completion.chunk',
                                    choices=[dict(index=0, delta=dict(content='Hello\nthere'), finish_reason=None)])
        with patch.object(system_one, 'route_to_conversation', return_value=-1), \
             patch.object(llm, 'message', return_value=iter([chunk])), \
             patch.object(llm, 'create_title', return_value='Greeting'):
            response = self.client.post('/messages', json={
                'conversation': dict(conversation_id=-1, title='', created_at='', updated_at=''),
                'content': 'Hi'}, buffered=True)
        self.assertEqual(response.mimetype, 'text/event-stream')
        self.assertEqual(response.headers['X-Accel-Buffering'], 'no')
        self.assertIn('data: Hello\ndata: there\n\n', response.text)
        self.assertIn('event: done', response.text)
        conversation = conversations.list_all()[0]
        self.assertEqual(conversation['title'], 'Greeting')
        self.assertEqual(messages.list_for_conversation(conversation['conversation_id'])[-1]['content'], 'Hello\nthere')

    def test_remote_router_validates_choice_and_falls_back(self):
        conversation = conversations.create('Existing')
        identifier = conversation['conversation_id']
        provider = MagicMock()
        completion = provider.with_options.return_value.chat.completions.create
        def reply(choice):
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
                content=json.dumps({'conversation_id': choice})))])
        completion.side_effect = [reply(identifier), reply(99999), RuntimeError('offline')]
        with patch.object(config, 'CONVERSATION_ROUTER', 'groq'), patch.object(llm, 'client', provider):
            self.assertEqual(system_one.route_to_conversation('Continue'), identifier)
            with self.assertLogs('agent.system_one', level='ERROR'):
                self.assertEqual(system_one.route_to_conversation('Unrelated'), -1)
                self.assertEqual(system_one.route_to_conversation('Offline'), -1)


if __name__ == '__main__':
    unittest.main()
