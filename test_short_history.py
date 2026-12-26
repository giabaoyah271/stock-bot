import unittest
from unittest.mock import patch
import pandas as pd
from short_history import skip_short

class ShortHistoryTests(unittest.TestCase):
    def test_short_frame_is_skipped_with_reason(self):
        short=pd.DataFrame({"close":[1.,2.]})
        with patch("short_history.st.warning") as warn:
            self.assertTrue(skip_short(lambda s,tf:short)("VPX","Tuần").empty)
        self.assertIn("VPX",warn.call_args[0][0])
    def test_other_frames_pass_through(self):
        for d in (pd.DataFrame({"Trend":[1]}),pd.DataFrame()):
            with patch("short_history.st.warning") as warn:
                self.assertIs(skip_short(lambda s,tf:d)("HPG","Ngày"),d)
            warn.assert_not_called()
if __name__=="__main__": unittest.main()
