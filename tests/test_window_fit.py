import unittest

from wigglinde.window_fit import fit_after_scale, fit_rect


class ScaleFitTest(unittest.TestCase):
    def test_full_hd_change_clamps_only_the_height(self):
        rect, logical = fit_rect((0, 0, 1920, 1020), (22, 55), (550, 175),
                                 (820, 650), 1.5)
        self.assertEqual(rect, (550, 1, 1252, 1019))
        self.assertEqual(logical, (820, 643))

    def test_different_work_areas(self):
        for area in ((-1920, 40, 0, 1080), (32, 0, 1366, 728), (0, -1080, 1920, -60)):
            for scale in (1, 1.25, 1.5, 1.75, 2):
                for origin in ((-2000, 20), (640, 360), (2300, 900)):
                    (x, y, w, h), size = fit_rect(area, (22, 55), origin, (820, 650), scale)
                    self.assertTrue(area[0] <= x < x + w <= area[2])
                    self.assertTrue(area[1] <= y < y + h <= area[3])
                    self.assertTrue(size[0] <= 820 and size[1] <= 650)

    def test_no_reposition_if_already_inside(self):
        self.assertEqual(fit_rect((0, 0, 1920, 1040), (16, 39), (200, 30),
                                  (820, 650), 1), ((200, 30, 836, 689), (820, 650)))

    def test_leave_maximized_minimized_and_hidden_windows_alone(self):
        for state in ("zoomed", "iconic", "withdrawn"):
            window = type("Window", (), {"state": lambda self: state})()
            fit_after_scale(window, 1.5, (780, 600))
