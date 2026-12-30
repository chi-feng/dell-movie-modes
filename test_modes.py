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
            for key in [
                "renderer_selected",
                "idle",
                "factory",
                "preset",
                "switch",
                "renderer",
                "status",
            ]
        }
        self.deps["status"].side_effect = lambda: self.state
        self.deps["switch"].side_effect = change
        ctx = patch.dict(env, self.deps)
        ctx.start()
        self.addCleanup(ctx.stop)

    def test_display_without_mpc(self):
        self.deps["renderer_selected"].return_value = False
        app["configure"]("p3")
        self.assertEqual(self.state, 1)
        app["configure"]("hdr")
        self.assertEqual(self.state, 2)
        self.deps["renderer"].assert_not_called()
        self.deps["idle"].assert_not_called()

    def test_auto_requires_renderer_before_switching(self):
        self.deps["renderer_selected"].return_value = False
        with self.assertRaisesRegex(RuntimeError, "Auto requires"):
            app["configure"]("auto")
        self.deps["switch"].assert_not_called()
        self.deps["factory"].assert_not_called()

    def test_clip_does_not_require_renderer(self):
        with patch.object(env["sp"], "Popen") as launch, patch.object(
            Path, "is_file", return_value=True
        ):
            self.deps["renderer_selected"].return_value = False
            app["movie"]("HDR-steps.mp4")
            launch.assert_called_once()
            self.deps["renderer"].assert_not_called()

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

    def test_renderer_preserves_video_choices(self):
        reg = Mock()
        reg.CreateKeyEx = unittest.mock.MagicMock()
        with patch.dict(env, {"reg": reg}):
            app["renderer"]("hdr")
            written = {call.args[1] for call in reg.SetValueEx.call_args_list}
            self.assertIn("HdrPassthrough", written)
            self.assertFalse({"VPSuperResolution", "VPRTXVideoHDR"} & written)

    def test_video_options(self):
        reg = unittest.mock.MagicMock()
        with patch.dict(env, {"reg": reg}):
            self.assertRaises(ValueError, app["set_video_options"], 5, 0)
            reg.SetValueEx.assert_not_called()
            app["set_video_options"](3, 0)
            self.assertEqual(
                [(x.args[1], x.args[4]) for x in reg.SetValueEx.call_args_list],
                [("VPSuperResolution", 3), ("VPRTXVideoHDR", 0)],
            )

    def test_lab_launch_independent(self):
        with patch.object(env["sp"], "Popen") as launch:
            app["launch_lab"]()
            self.assertTrue(launch.call_args.args[0][-1].endswith("DisplayLab.pyw"))
            self.deps["idle"].assert_not_called()
            self.deps["switch"].assert_not_called()

    def test_files(self):
        for file in [
            "Playback-guide.txt",
            "HDR-red.mp4",
            "Red-check.html",
            "HDR-steps.mp4",
            "SDR-steps.mp4",
        ]:
            self.assertGreater(app["resource"](file).stat().st_size, 500)
