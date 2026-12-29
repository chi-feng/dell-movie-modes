import runpy
import unittest
from pathlib import Path
from unittest.mock import Mock, patch, call

app = runpy.run_path(str(Path(__file__).with_name("MovieModes.pyw")))
env = app["movie"].__globals__


class PlaybackTests(unittest.TestCase):
    def test_files(self):
        for name in ["Playback-guide.txt", "HDR-steps.mp4", "SDR-steps.mp4"]:
            self.assertGreater(app["resource"](name).stat().st_size, 500)

    def test_hdr_cleanup(self):
        for start in [0, 1]:
            switch, renderer = Mock(), Mock()
            with patch.dict(env, idle=Mock(), switch=switch, renderer=renderer,
                            status=Mock(side_effect=[start, 2, 2, start, start]),
                            player=Path(__file__), sp=Mock()):
                env["sp"].run.side_effect = OSError("launch failed")
                with self.assertRaisesRegex(OSError, "launch failed"):
                    app["movie"](__file__)
                self.assertEqual(switch.call_args_list, [call(16, True), call(16, False)])
                self.assertEqual(renderer.call_args_list, [call(True), call(False)])

    def test_pattern_routes(self):
        with patch.dict(env, idle=Mock(), renderer=Mock(), movie=Mock(),
                        status=Mock(return_value=1), sp=Mock()):
            app["pattern"](False, False)
            app["pattern"](True, False)
            app["pattern"](True, True)
            names = [Path(c.args[0][-1]).name for c in env["sp"].Popen.call_args_list]
            self.assertEqual(names, ["SDR-steps.mp4", "HDR-steps.mp4"])
            env["movie"].assert_called_once_with(app["resource"]("HDR-steps.mp4"))

    def test_refuse_hdr_desktop(self):
        with patch.dict(env, idle=Mock(), renderer=Mock(), status=Mock(return_value=2),
                        switch=Mock(), player=Path(__file__)):
            with self.assertRaises(RuntimeError):
                app["movie"](__file__)
            env["switch"].assert_not_called()
            env["renderer"].assert_not_called()
