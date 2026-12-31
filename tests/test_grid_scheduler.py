import unittest
from server.grid_scheduler import select
class SchedulerTests(unittest.TestCase):
    def test_selection(self):
        base={"name":"cpu","kind":"compute","authenticated":True,"authorized":True,"models":{"m":"d"},"observed_at":90,"active_jobs":0,"free_ram_gib":20,"free_vram_gib":0}
        gpu={**base,"name":"gpu","free_vram_gib":12}
        self.assertEqual(select("m","d",[base,gpu],100,8)["selected"]["node"],"gpu")
        for change in ({"authenticated":False},{"authorized":False},{"observed_at":69},{"observed_at":101},{"active_jobs":1},{"models":{"m":"wrong"}},{"kind":"storage"},{"free_ram_gib":1},{"free_vram_gib":float("nan")}):
            self.assertIsNone(select("m","d",[{**base,**change}],100,8)["selected"])
        self.assertFalse(select("m","d",[gpu],100,8)["dispatched"])
