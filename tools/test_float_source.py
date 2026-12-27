from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

from workflow_float_source import remove_runner


def locked():
    error = PermissionError("test executable is still mapped")
    error.winerror = 32
    return error


@patch("workflow_float_source.sleep")
class RunnerCleanupTests(TestCase):
    def test_transient_executable_mapping(self, sleep):
        path = Mock(spec=Path)
        path.unlink.side_effect = [locked(), locked(), None]
        remove_runner(path)
        self.assertEqual(path.unlink.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    def test_persistent_lock_fails_within_a_bounded_wait(self, sleep):
        path = Mock(spec=Path)
        path.unlink.side_effect = locked()
        with self.assertRaises(PermissionError):
            remove_runner(path)
        self.assertLessEqual(sum(call.args[0] for call in sleep.call_args_list), 2)
        self.assertGreater(sleep.call_count, 0)

    def test_unrelated_permission_error_is_immediate(self, sleep):
        path = Mock(spec=Path)
        path.unlink.side_effect = PermissionError("write denied")
        with self.assertRaises(PermissionError):
            remove_runner(path)
        sleep.assert_not_called()
