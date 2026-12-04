import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from labs.lab6.app import create_app


API = "/api/v1"


class GameApiTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.save_file = Path(directory) / "saves" / "heroes.json"
        self.app = create_app(self.save_file)
        self.client = self.enterContext(TestClient(self.app, raise_server_exceptions=False))

    def create_hero(self, name="Маг Артур", class_code="mage"):
        return self.client.post(f"{API}/heroes", json={"name": name, "heroClassCode": class_code, "gold": 999})

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status, response.text)
        self.assertEqual(response.json()["code"], code)
        self.assertEqual(set(response.json()), {"code", "message", "fields"})

    def test_swagger_and_catalogs(self):
        docs = self.client.get("/docs")
        self.assertEqual(docs.status_code, 200)
        self.assertIn("Swagger UI", docs.text)
        paths = self.client.get("/openapi").json()["paths"]
        self.assertEqual(sum(len(methods) for methods in paths.values()), 12)
        for endpoint in ("hero-classes", "locations", "tactics", "shop/items"):
            with self.subTest(endpoint=endpoint):
                response = self.client.get(f"{API}/{endpoint}")
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.json())
        self.assertEqual(self.client.get(f"{API}/heroes").json(), [])

    def test_create_read_and_duplicate(self):
        created = self.create_hero()
        self.assertEqual(created.status_code, 201, created.text)
        path = created.headers["Location"]
        self.assertIn("%20", path)
        self.assertEqual(self.client.get(path).json(), created.json())
        self.assertEqual(created.json()["gold"], 50)
        self.assertEqual(self.client.get(f"{API}/heroes").json(), [created.json()])
        self.assert_error(self.create_hero(), 409, "HERO_NAME_TAKEN")

    def test_validation_unknown_code_and_missing_hero(self):
        invalid = self.create_hero("   ")
        self.assert_error(invalid, 400, "VALIDATION_ERROR")
        self.assertEqual(invalid.json()["fields"][0]["field"], "name")
        self.assert_error(self.create_hero(class_code="unknown"), 400, "UNKNOWN_CODE")
        self.assert_error(self.client.get(f"{API}/heroes/absent"), 404, "HERO_NOT_FOUND")

    def test_purchase_equip_sell_and_preserve_inventory_after_error(self):
        path = self.create_hero().headers["Location"]
        purchased = self.client.post(f"{path}/purchases", json={"itemCode": "chainmail"})
        self.assertEqual(purchased.status_code, 200, purchased.text)
        self.assertEqual(purchased.json()["goldChange"], -40)
        insufficient = self.client.post(f"{path}/purchases", json={"itemCode": "iron-sword"})
        self.assert_error(insufficient, 409, "INSUFFICIENT_GOLD")
        invalid = self.client.post(f"{path}/sales", json={"inventoryIndex": 1})
        self.assert_error(invalid, 400, "INVALID_INVENTORY_INDEX")
        self.assertEqual(self.client.get(path).json(), purchased.json()["hero"])
        equipped = self.client.post(f"{path}/equipment-changes", json={"inventoryIndex": 0})
        self.assertEqual(equipped.status_code, 200, equipped.text)
        self.assertEqual(equipped.json()["hero"]["armor"]["code"], "chainmail")
        sold = self.client.post(f"{path}/sales", json={"inventoryIndex": 0})
        self.assertEqual(sold.status_code, 200, sold.text)
        self.assertGreater(sold.json()["goldChange"], 0)
        self.assertEqual(sold.json()["hero"]["inventory"], [])
        self.assertEqual(self.client.get(path).json(), sold.json()["hero"])

    def test_expedition_journal_and_restart(self):
        path = self.create_hero().headers["Location"]
        other_path = self.create_hero("Другой маг").headers["Location"]
        route = f"{path}/expeditions"
        self.assertEqual(self.client.get(route).json(), [])
        result = self.client.post(route, json={"locationCode": "forest", "tacticCode": "cautious"})
        self.assertEqual(result.status_code, 200, result.text)
        report = result.json()["expedition"]
        self.assertEqual(report["tacticCode"], "cautious")
        self.assertTrue(report["battle"]["events"])
        self.assertEqual(self.client.get(route).json(), [report])
        self.assertEqual(self.client.get(f"{other_path}/expeditions").json(), [])
        with TestClient(create_app(self.save_file)) as restarted:
            self.assertEqual(restarted.get(path).json(), result.json()["hero"])
            self.assertEqual(restarted.get(route).json(), [])

    def test_storage_failure_is_reported_without_publishing_hero(self):
        repository = self.app.state.game.game.heroes
        with patch.object(repository, "save", side_effect=OSError("private path")):
            with self.assertLogs("labs.lab6.handlers", level="ERROR"):
                response = self.create_hero()
        self.assert_error(response, 500, "INTERNAL_ERROR")
        self.assertNotIn("private path", response.text)
        self.assertEqual(self.client.get(f"{API}/heroes").json(), [])


if __name__ == "__main__":
    unittest.main()
