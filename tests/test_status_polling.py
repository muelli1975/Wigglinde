"""Check status repainting without a display or model execution."""
import queue
import threading
import unittest
from unittest.mock import Mock, call, patch

from wigglinde.app import WigglindeApp


class StatusPolling(unittest.TestCase):
    def test_redraw_only_visible_changes_but_keep_progress_and_stop(self):
        gui = Mock(events=queue.Queue(), running=True, started=10,
                   cancel_event=threading.Event(), elapsed_seconds=0,
                   status_value=('starting', {}))
        gui._set_status.side_effect = lambda *a, **kw: WigglindeApp._set_status(gui, *a, **kw)
        with patch('wigglinde.app.time.monotonic', return_value=10.5) as clock:
            for i in range(1, 10):
                gui.events.put(('progress', ('MP4', i/10)))
                WigglindeApp._poll(gui)
            self.assertEqual(gui.progress.set.call_args_list, [call(i/10) for i in range(1, 10)])
            gui._show_elapsed.assert_not_called()
            gui._show_status.assert_called_once()
            self.assertEqual(gui.status_value, ('pipeline', {'text': 'MP4'}))
            clock.return_value = 11.1
            gui.events.put(('progress', ('Finish', .98)))
            WigglindeApp._poll(gui)
            self.assertEqual(gui.elapsed_seconds, 1)
            gui._show_elapsed.assert_called_once()
            self.assertEqual(gui.status_value, ('pipeline', {'text': 'Finish'}))
            gui.cancel_event.set()
            gui.events.put(('progress', ('MP4', .99)))
            gui.events.put(('done', (0, [], True, None)))
            WigglindeApp._poll(gui)
            self.assertFalse(gui.running)
            self.assertEqual(gui.status_value, ('cancelled', {'count': 0}))
            self.assertEqual(gui._show_status.call_count, 3)
            gui.progress.set.assert_called_with(.98)
            gui._set_busy.assert_called_once_with(False)
            gui._play_ready_sound.assert_not_called()
            self.assertEqual(gui.after.call_count, 11)
