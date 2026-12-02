import unittest
from nexora.core.engine_catalog import ENGINE_CATALOG


class EngineCatalogTests(unittest.TestCase):
    def test_approved_engine_names_exist(self):
        self.assertEqual(
            set(ENGINE_CATALOG),
            {"Spark", "Core", "Insight", "Forge", "Council", "Apex"},
        )

    def test_only_spark_is_connected_in_this_phase(self):
        active = [name for name, info in ENGINE_CATALOG.items() if info["status"] == "active_local"]
        self.assertEqual(active, ["Spark"])

    def test_tiers_are_consistent(self):
        self.assertEqual(ENGINE_CATALOG["Spark"]["tier"], "Free")
        self.assertEqual(ENGINE_CATALOG["Core"]["tier"], "Free")
        self.assertEqual(ENGINE_CATALOG["Insight"]["tier"], "Plus")
        self.assertEqual(ENGINE_CATALOG["Forge"]["tier"], "Plus")
        self.assertEqual(ENGINE_CATALOG["Council"]["tier"], "Plus Special")
        self.assertEqual(ENGINE_CATALOG["Apex"]["tier"], "Pro")


if __name__ == "__main__":
    unittest.main()


    def test_engine_names_are_complete(self):
        from nexora.core.engine_catalog import ENGINE_CATALOG
        self.assertEqual(
            set(ENGINE_CATALOG.keys()),
            {"Spark", "Core", "Insight", "Forge", "Council", "Apex"}
        )
