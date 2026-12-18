import tempfile
import unittest
from pathlib import Path
from launch import find_shared, is_shared, REQUIRED

class LaunchTests(unittest.TestCase):
    def test_only_complete_drive_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            incomplete = root / 'incomplete'
            incomplete.mkdir()
            complete = root / 'complete'
            complete.mkdir()
            for name in REQUIRED:
                (complete / name).mkdir()
            self.assertFalse(is_shared(incomplete))
            self.assertEqual(find_shared([incomplete, complete, complete]), [complete.resolve()])

if __name__ == '__main__':
    unittest.main()
