import runpy, unittest
from pathlib import Path
from unittest.mock import Mock, patch

app = runpy.run_path(str(Path(__file__).with_name("MovieModes.pyw")))
env = app["movie"].__globals__


class Tests(unittest.TestCase):
    def setUp(self):
        self.state = 2

        def change(kind, on):
            self.state = (2 if kind == 16 else 1) if on else 0

        self.deps = {
            key: Mock()
            for key in ["idle", "factory", "preset", "switch", "renderer", "status"]
        }
        self.deps["status"].side_effect = lambda: self.state
        self.deps["switch"].side_effect = change
        ctx = patch.dict(env, self.deps)
        ctx.start()
        self.addCleanup(ctx.stop)

    def test_auto(self):
        app["configure"]("auto")
        self.assertEqual(self.state, 1)
        self.deps["preset"].assert_called_once()
        self.deps["factory"].assert_called_once()
        self.assertEqual(app["MODES"]["auto"], (1, 2))

    def test_hdr(self):
        self.state = 1
        app["configure"]("hdr")
        self.assertEqual(self.state, 2)
        self.deps["renderer"].assert_called_once_with("hdr")

    def test_sdr(self):
        app["configure"]("p3")
        self.assertEqual(self.state, 1)
        self.deps["factory"].assert_not_called()

    def test_busy(self):
        self.deps["idle"].side_effect = RuntimeError
        self.assertRaises(RuntimeError, app["configure"], "auto")
        self.deps["switch"].assert_not_called()

    def test_restore(self):
        self.deps["preset"].side_effect = RuntimeError
        self.assertRaises(RuntimeError, app["configure"], "auto")
        self.assertEqual(self.state, 2)

    def test_files(self):
        for file in [
            "Playback-guide.txt",
            "HDR-red.mp4",
            "Red-check.html",
            "HDR-steps.mp4",
            "SDR-steps.mp4",
        ]:
            self.assertGreater(app["resource"](file).stat().st_size, 500)
