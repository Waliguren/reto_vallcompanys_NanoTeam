"""Pruebas de autorización, serialización e idempotencia del envío de prompts."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import dispatch
import server


class Request(server.Handler):
    def __init__(self, body, headers=None):
        self.path = '/api/prompts'
        raw = json.dumps(body).encode()
        self.headers = {'Host': '172.25.1.227:8765', 'Content-Type': 'application/json',
                        'Content-Length': str(len(raw)), 'X-NanoTeam-Request': 'prompt',
                        **(headers or {})}
        self.client_address = ('172.25.0.37', 10000)
        self.rfile = io.BytesIO(raw)
        self.reply = None

    def respond(self, body, mime=None, status=200, extra=None):
        self.reply = status, body

    def send_error(self, code, *_):
        self.reply = code, ''


class SecurityTests(unittest.TestCase):
    def test_remote_prompt_requires_session(self):
        request = Request({'machine': 'Windows A', 'prompt': 'hola'})
        with patch.object(dispatch, 'submit') as submit:
            request.do_POST()
            self.assertEqual(request.reply[0], 401)
            submit.assert_not_called()

    def test_custom_header_required_even_with_session(self):
        request = Request({}, {'Cookie': 'nanoteam_session=' + server.SESSION,
                               'X-NanoTeam-Request': ''})
        with patch.object(dispatch, 'submit') as submit:
            request.do_POST()
            self.assertEqual(request.reply[0], 403)
            submit.assert_not_called()

    def test_cross_origin_prompt_rejected(self):
        request = Request({}, {'Cookie': 'nanoteam_session=' + server.SESSION,
                               'Origin': 'http://example.com'})
        with patch.object(dispatch, 'submit') as submit:
            request.do_POST()
            self.assertEqual(request.reply[0], 403)
            submit.assert_not_called()


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = patch.object(dispatch, 'DIRECTORY', Path(self.temp.name))
        self.directory.start()
        self.start = patch.object(dispatch.threading.Thread, 'start')
        self.start.start()
        dispatch.JOBS.clear()
        dispatch.QUEUES.clear()
        self.machine = {'name': 'Windows B', 'host': 'user@host', 'key': 'key'}

    def tearDown(self):
        self.start.stop()
        self.directory.stop()
        self.temp.cleanup()
        dispatch.JOBS.clear()
        dispatch.QUEUES.clear()

    def test_same_request_only_enqueued_once(self):
        first = dispatch.submit(self.machine, 'hola', 'read-only', 'request_123')
        second = dispatch.submit(self.machine, 'hola', 'read-only', 'request_123')
        self.assertEqual(first['id'], second['id'])
        self.assertEqual(dispatch.QUEUES['Windows B'].qsize(), 1)
        with self.assertRaises(ValueError):
            dispatch.submit(self.machine, 'otro mensaje', 'read-only', 'request_123')

    def test_invalid_mode_does_not_enqueue(self):
        with self.assertRaises(ValueError):
            dispatch.submit(self.machine, 'hola', 'danger-full-access', 'request_123')
        self.assertEqual(dispatch.JOBS, [])

    def test_local_machine_is_not_remote_target(self):
        with self.assertRaises(ValueError):
            dispatch.submit({'local': True, 'name': 'Mac'}, 'hola', 'read-only', 'request_123')

    def test_multiline_user_prompt_is_preserved(self):
        text = 'Primera línea\n```python\nprint("hola")\n```'
        messages = server.parse_messages('[2026-11-28T15:00:00Z] USER · ' + text)
        self.assertEqual(messages[0]['kind'], 'user')
        self.assertEqual(messages[0]['text'], text)


if __name__ == '__main__':
    unittest.main()
