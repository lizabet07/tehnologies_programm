import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import URL, func, select

from labs.lab4.items import CHAINMAIL, FIERY, IRON_SWORD, SHARP
from labs.lab4.persistent_game import PersistentGameFacade
from labs.lab6.app import create_app

from .database import open_database
from .model import HeroItemEntity
from .repository import SqlAlchemyHeroRepository


class SqlAlchemyHeroRepositoryTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(TemporaryDirectory()))
        self.url = URL.create("sqlite", database=str(directory / "heroes.sqlite"))

    def open_engine(self):
        engine = open_database(self.url)
        self.addCleanup(engine.dispose)
        return engine

    def test_round_trip_and_update(self):
        engine = self.open_engine()
        game = PersistentGameFacade(repository_factory=lambda catalog: SqlAlchemyHeroRepository(engine, catalog))
        hero = game.create_hero("Merlin", "mage")
        sword = game.catalog.create(IRON_SWORD)
        sword.enchant(SHARP)
        sword.enchant(FIERY)
        hero.add_item(sword)
        hero.add_item(game.catalog.create(CHAINMAIL))
        hero.spend_gold(13)
        hero.gain_experience(110)
        hero.receive_hit(8)
        hero.achievements.extend(["Первая кровь", "Счастливчик"])
        game.save(hero)

        with self.open_engine().connect() as connection:
            self.assertEqual(connection.scalar(select(func.count()).select_from(HeroItemEntity)), 4)

        repository = SqlAlchemyHeroRepository(self.open_engine(), game.catalog)
        restored = repository.find("Merlin")
        self.assertEqual(repository.snapshot.encode(restored), repository.snapshot.encode(hero))
        self.assertEqual(restored.health, hero.health)
        self.assertEqual([entry.name for entry in repository.all()], ["Merlin"])
        self.assertIsNone(repository.find("missing"))

        restored.equip(restored.inventory[0])
        restored.remove_item(restored.inventory[0])
        repository.save(restored)
        self.assertEqual(repository.snapshot.encode(repository.find("Merlin")), repository.snapshot.encode(restored))
        with engine.connect() as connection:
            self.assertEqual(connection.scalar(select(func.count()).select_from(HeroItemEntity)), 3)

    def test_api_restores_hero_after_restart(self):
        env = {"GAME_STORAGE": "orm", "GAME_DATABASE_URL": self.url.render_as_string()}
        with patch.dict(os.environ, env):
            with TestClient(create_app()) as client:
                created = client.post("/api/v1/heroes", json={"name": "Merlin", "heroClassCode": "mage"})
                self.assertEqual(created.status_code, 201, created.text)
                path = created.headers["Location"]
                purchase = client.post(f"{path}/purchases", json={"itemCode": "chainmail"})
                self.assertEqual(purchase.status_code, 200, purchase.text)
            with TestClient(create_app()) as client:
                self.assertEqual(client.get(path).json(), purchase.json()["hero"])
