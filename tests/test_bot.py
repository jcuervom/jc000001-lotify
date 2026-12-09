import os
import unittest
from unittest.mock import Mock, patch

import requests
from bot import Config, NotificationState, get_current_lot, parse_current_lot, send_telegram_notification


class ParserTests(unittest.TestCase):
    def test_original_text_layout(self):
        html = '<p>COMISARÍA DE LORCA HASTA LOTE 220 / 2024</p>'
        self.assertEqual(parse_current_lot(html, 'comisaria de lorca'), 220)

    def test_table_layout(self):
        html = '<table><tr><td>COMISARÍA DE LORCA</td><td>HASTA LOTE 221</td></tr></table>'
        self.assertEqual(parse_current_lot(html, 'COMISARÍA DE LORCA'), 221)

    def test_missing_and_ambiguous(self):
        self.assertIsNone(parse_current_lot('<p>other</p>', 'Lorca'))
        self.assertIsNone(parse_current_lot('<p>Lorca HASTA LOTE 1</p><p>Lorca HASTA LOTE 2</p>', 'Lorca'))

    def test_no_partial_word_match(self):
        self.assertIsNone(parse_current_lot('<p>Florca HASTA LOTE 1</p>', 'Lorca'))

    def test_http_timeout(self):
        session = Mock()
        session.get.return_value.text = '<p>Lorca HASTA LOTE 3</p>'
        self.assertEqual(get_current_lot(session, 'Lorca'), 3)
        self.assertEqual(session.get.call_args.kwargs['timeout'], (5, 20))


class NotificationTests(unittest.TestCase):
    def setUp(self):
        self.config = Config(220, 'Lorca', 'secret-test-token', '123')

    def test_regular_and_goal_notifications(self):
        state = NotificationState()
        self.assertTrue(state.should_notify(219, self.config, 0))
        self.assertTrue(state.should_notify(220, self.config, 1))
        state.mark_sent(220, self.config, 1)
        self.assertFalse(state.should_notify(221, self.config, 2))
        self.assertTrue(state.should_notify(219, self.config, 3))
        self.assertTrue(state.should_notify(220, self.config, 4))

    def test_optional_reminders(self):
        config = Config(220, 'Lorca', 'token', '123', goal_repeat_seconds=300)
        state = NotificationState()
        state.mark_sent(220, config, 0)
        self.assertFalse(state.should_notify(220, config, 299))
        self.assertTrue(state.should_notify(220, config, 300))

    def test_telegram_failure_redacts_token(self):
        session = Mock()
        session.post.side_effect = requests.Timeout('secret-test-token')
        with self.assertRaises(RuntimeError) as err:
            send_telegram_notification(session, self.config, 'message')
        self.assertNotIn(self.config.token, str(err.exception))
        self.assertNotIn(self.config.token, repr(self.config))

    def test_telegram_rejection_and_success(self):
        session = Mock()
        session.post.return_value.status_code = 200
        session.post.return_value.json.return_value = {'ok': False}
        with self.assertRaises(RuntimeError):
            send_telegram_notification(session, self.config, 'message')
        session.post.return_value.json.return_value = {'ok': True}
        send_telegram_notification(session, self.config, 'message')

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_config(self):
        with self.assertRaisesRegex(ValueError, 'TARGET_LOT'):
            Config.from_env()

    @patch.dict(os.environ, {'TARGET_LOT': '220', 'TARGET_COMISARIA': 'Lorca', 'TELEGRAM_BOT_TOKEN': 'token', 'TELEGRAM_CHAT_ID': '123', 'POLL_SECONDS': '1'}, clear=True)
    def test_minimum_poll_interval(self):
        with self.assertRaisesRegex(ValueError, 'POLL_SECONDS'):
            Config.from_env()


if __name__ == '__main__':
    unittest.main()
