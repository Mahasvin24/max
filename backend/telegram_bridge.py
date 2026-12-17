"""Long-poll Telegram for one authorized private chat and deliver Max's outbox."""
import argparse
import hmac
import json
import os
import secrets
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

import config  # Loads the local environment when running outside systemd.


def request(url, payload, *, token=None, method='POST', timeout=15):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    try:
        with urlopen(Request(url, json.dumps(payload).encode(), headers, method=method), timeout=timeout) as response:
            return json.load(response)
    except HTTPError as error:
        raise RuntimeError(f'HTTP {error.code}') from None
    except (URLError, TimeoutError, OSError, ValueError):
        raise RuntimeError('Connection or response failed') from None


def telegram(method, payload, timeout=15):
    token = os.environ['MAX_TELEGRAM_BOT_TOKEN']
    response = request(f'https://api.telegram.org/bot{token}/{method}', payload, timeout=timeout)
    if not response.get('ok'):
        raise RuntimeError(f'Telegram API error {response.get("error_code", "unknown")}')
    return response['result']


def bridge(path, payload=None, method='POST', timeout=15):
    return request('http://127.0.0.1:8000/internal/telegram/' + path, payload or {},
                   token=os.environ['MAX_BRIDGE_TOKEN'], method=method, timeout=timeout)


def private_message(update):
    message = update.get('message', {})
    chat = message.get('chat', {})
    sender = message.get('from', {})
    if chat.get('type') != 'private' or sender.get('is_bot') or chat.get('id') != sender.get('id'):
        return None
    if not isinstance(chat.get('id'), int) or chat['id'] <= 0 or not isinstance(message.get('text'), str):
        return None
    return chat['id'], message['text'].strip()


def pair():
    code = secrets.token_hex(8)
    print(f'Send this exact message privately to your bot: /start {code}', flush=True)
    offset = 0
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        for update in telegram('getUpdates', {'offset': offset, 'timeout': 10, 'allowed_updates': ['message']}, timeout=20):
            offset = update['update_id'] + 1
            message = private_message(update)
            if message and hmac.compare_digest(message[1].encode(), f'/start {code}'.encode()):
                print(f'MAX_TELEGRAM_CHAT_ID={message[0]}', flush=True)
                return
    raise RuntimeError('Pairing timed out')


def deliver(chat_id):
    item = bridge('claim')['item']
    if not item:
        return
    key = quote(item['id'], safe='')
    state = 'uncertain'
    try:
        # Telegram accepts at most 4096 characters per text message.
        # Use a conservative chunk size for text containing multi-unit characters.
        for start in range(0, len(item['text']), 2000):
            telegram('sendMessage', {'chat_id': chat_id, 'text': item['text'][start:start + 2000]})
        state = 'submitted'
    finally:
        bridge('result/' + key, {'state': state}, method='PUT')


def run(chat_id):
    offset = 0
    bot_id = telegram('getMe', {})['id']
    while True:
        try:
            updates = telegram('getUpdates', {'offset': offset, 'timeout': 5, 'allowed_updates': ['message']}, timeout=15)
            bridge('status', {'state': 'connected'})
            for update in updates:
                message = private_message(update)
                if message and message[0] == chat_id and message[1] and not message[1].startswith('/start'):
                    bridge('inbound', {'id': f'{bot_id}:{update["update_id"]}', 'text': message[1][:8000], 'sent_at': update['message']['date']}, timeout=180)
                offset = update['update_id'] + 1
            deliver(chat_id)
        except RuntimeError as error:
            print(f'Telegram bridge: {error}', flush=True)
            try:
                bridge('status', {'state': 'offline'})
            except RuntimeError:
                pass
            time.sleep(5)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--pair', action='store_true')
    args = parser.parse_args()
    if not os.getenv('MAX_TELEGRAM_BOT_TOKEN'):
        parser.error('Set MAX_TELEGRAM_BOT_TOKEN')
    if args.pair:
        pair()
        return
    chat = os.getenv('MAX_TELEGRAM_CHAT_ID', '')
    if not chat.isascii() or not chat.isdecimal() or int(chat) < 1 or not os.getenv('MAX_BRIDGE_TOKEN'):
        parser.error('Set MAX_TELEGRAM_CHAT_ID and MAX_BRIDGE_TOKEN')
    run(int(chat))


if __name__ == '__main__':
    main()
