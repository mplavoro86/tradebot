import copy, unittest, bot, dashboard
D = bot.DAY; NOW = 100 * D + 60_000
def series(f): return [(i * D, f(i)) for i in range(101)]
up, down = series(lambda i: 100 + i), series(lambda i: 300 - i)
class T(unittest.TestCase):
    def test_koopt_eenmaal_per_dag(self):
        s = bot.new_state(); bot.run(s, lambda c: up, NOW); bot.run(s, lambda c: up, NOW + 1_800_000)
        self.assertEqual(len(s["log"]), 3); self.assertAlmostEqual(bot.total(s), 50 * (1 - .003), places=6)
    def test_koopt_niet_in_daling(self):
        s = bot.new_state(); bot.run(s, lambda c: down, NOW); self.assertEqual(s["log"], [])
    def test_noodstop(self):
        s = bot.new_state(); bot.run(s, lambda c: up, NOW)
        crash = up[:-1] + [(100 * D, 100.0)]
        bot.run(s, lambda c: crash, NOW + 1); self.assertTrue(s["gestopt"]); self.assertEqual(len(s["log"]), 6)
        bot.run(s, lambda c: up, NOW + 2); self.assertEqual(len(s["log"]), 6)
    def test_storing_verandert_niets(self):
        s = bot.new_state(); old = copy.deepcopy(s)
        def f(c):
            if c == "SOL": raise OSError("weg")
            return up
        with self.assertRaises(OSError): bot.run(s, f, NOW)
        self.assertEqual(s, old)
    def test_oude_koers_geweigerd(self):
        with self.assertRaises(RuntimeError): bot.run(bot.new_state(), lambda c: up, NOW + 5 * D)
    def test_minimum(self):
        s = bot.new_state(); s["munten"]["SOL"]["cash"] = 4.0; s["inleg"] = 44
        bot.run(s, lambda c: up, NOW); self.assertEqual({e["munt"] for e in s["log"]}, {"BTC", "ETH"})
    def test_pagina(self):
        s = bot.new_state(); bot.run(s, lambda c: up, NOW); s["log"][0]["reden"] = "</script><b>"
        h = dashboard.render(s); self.assertNotIn("</script><b>", h); self.assertNotIn("__DATA__", h)
    def test_niets_doen_vergelijking(self):
        s = bot.new_state(); bot.run(s, lambda c: up, NOW); self.assertAlmostEqual(s["historie"][-1][2], 50 * (1 - .003), places=3)
    def test_melding(self):
        s = bot.new_state(); self.assertIsNone(bot.melding(s, 0)); bot.run(s, lambda c: up, NOW)
        self.assertEqual(bot.melding(s, 0)[0], "BTC gekocht, ETH gekocht, SOL gekocht"); self.assertIsNone(bot.melding(s, 3))
        bot.run(s, lambda c: up[:-1] + [(100 * D, 100.0)], NOW + 1); t = bot.melding(s, 3)
        self.assertTrue(t[0].startswith("Noodstop: BTC verkocht")); self.assertIn("Resultaat: € -", t[1])
unittest.main()
