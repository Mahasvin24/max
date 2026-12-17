from unittest import TestCase
from unittest.mock import patch

import test_trial
from telegram_bridge import private_message

NOW = test_trial.NOW


class TelegramTests(TestCase):
    setUp = test_trial.TrialTests.setUp

    def test_private_message_requires_matching_sender(self):
        message = {'message': {'chat': {'type': 'private', 'id': 12}, 'from': {'id': 12}, 'text': 'Hello'}}
        self.assertEqual(private_message(message), (12, 'Hello'))
        message['message']['from']['id'] = 19
        self.assertIsNone(private_message(message))
        message['message']['chat']['type'] = 'group'
        self.assertIsNone(private_message(message))

    def test_reply_deduplication_on_shared_timeline(self):
        payload = {'id': '1:2', 'text': 'Hi Max'}
        path = '/internal/telegram/inbound'
        self.assertEqual(self.client.post(path, json=payload).status_code, 401)
        with patch('agent.llm.message', return_value=iter(['Hello'])) as agent:
            for _ in range(2):
                self.assertEqual(self.client.post(path, json=payload, headers=self.bridge).status_code, 200)
            agent.assert_called_once()
        self.assertEqual([(row['content'], row['source']) for row in self.client.get('/messages').json],
                         [('Hi Max', 'telegram'), ('Hello', 'telegram')])
        item = self.client.post('/internal/telegram/claim', headers=self.bridge).json['item']
        self.assertEqual(item['text'], 'Hello')
        self.assertEqual(self.client.put('/internal/telegram/result/' + item['id'],
                                        json={'state': 'submitted'}, headers=self.bridge).status_code, 200)
        self.assertIsNone(self.client.post('/internal/telegram/claim', headers=self.bridge).json['item'])
