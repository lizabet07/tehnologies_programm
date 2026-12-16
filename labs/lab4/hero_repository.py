import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Protocol

from .hero import Hero

from .patterns import HeroSnapshot


class HeroStore(Protocol):
    def find(self, name: str) -> Hero | None: ...

    def all(self) -> list[Hero]: ...

    def save(self, hero: Hero) -> None: ...


class HeroRepository:
    def __init__(self, path, catalog):
        self.codec = HeroSnapshot(catalog)
        self.path = Path(path)
        try:
            self._heroes = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            self._heroes = {}

    def find(self, name):
        data = self._heroes.get(name)
        return self.codec.decode(data) if data is not None else None

    def all(self):
        return [self.codec.decode(data) for data in self._heroes.values()]

    def save(self, hero):
        data = self.codec.encode(hero)
        data["health"] = hero.health
        updated = {**self._heroes, hero.name: data}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=self.path.parent, delete=False) as temporary:
            path = Path(temporary.name)
        try:
            path.write_text(json.dumps(updated, ensure_ascii=False, indent=2), encoding="utf-8")
            path.replace(self.path)
        finally:
            path.unlink(missing_ok=True)
        self._heroes = updated
