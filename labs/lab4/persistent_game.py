from collections.abc import Callable

from collections import defaultdict

from .dice import UnknownCodeError
from .hero import Hero
from .hero_repository import HeroRepository, HeroStore
from .items import CHAINMAIL, ELVEN_BOW, EMBER_STAFF, IRON_SWORD, PLATE_ARMOR, ItemCatalog, create_default_catalog
from .kits import HeroClass
from .patterns import Aggressive, Balanced, Cautious, GameFacade
from .world import Crypt, DragonLair, Forest, HauntedMansion, LocationRegistry, Merchant


class HeroNotFoundError(ValueError):
    pass


class HeroAlreadyExistsError(ValueError):
    pass


class InventoryIndexError(ValueError):
    pass


class PersistentGameFacade(GameFacade):
    tactics = {
        "balanced": (Balanced, "Обычная", "Атака и защита без дополнительных модификаторов."),
        "aggressive": (Aggressive, "Агрессивная", "Герой наносит и получает больше урона."),
        "cautious": (Cautious, "Осторожная", "Герой наносит и получает меньше урона."),
    }

    def __init__(self, save_file=None, *, repository_factory: Callable[[ItemCatalog], HeroStore] | None = None):
        self.catalog = create_default_catalog()
        locations = LocationRegistry([
            Forest(self.catalog), Crypt(self.catalog),
            DragonLair(self.catalog), HauntedMansion(self.catalog),
        ])
        self.heroes: HeroStore = (
            repository_factory(self.catalog) if repository_factory else HeroRepository(save_file, self.catalog)
        )
        super().__init__(locations, self.heroes)
        self.merchant = Merchant(self.catalog, [IRON_SWORD, ELVEN_BOW, EMBER_STAFF, CHAINMAIL, PLATE_ARMOR])
        self.expeditions = defaultdict(list)

    def get_hero(self, name):
        hero = self.heroes.find(name)
        if hero is None:
            raise HeroNotFoundError(f"Герой с именем {name} не существует")
        return hero

    def create_hero(self, name, class_code):
        if self.heroes.find(name) is not None:
            raise HeroAlreadyExistsError(f"Герой с именем {name} уже существует")
        hero_class = HeroClass.by_code(class_code)
        hero = (
            Hero.Builder()
            .set_name(name)
            .set_hero_class(hero_class)
            .set_starter_kit(hero_class.starter_kit(self.catalog))
            .build()
        )
        self.save(hero)
        return hero

    def purchase(self, name, code):
        hero = self.get_hero(name)
        item = self.merchant.buy(hero, code)
        self.save(hero)
        return item, hero

    def sell(self, name, index):
        hero = self.get_hero(name)
        item = self.inventory_item(hero, index)
        price = self.merchant.sell(hero, item)
        self.save(hero)
        return item, price, hero

    def equip(self, name, index):
        hero = self.get_hero(name)
        item = self.inventory_item(hero, index)
        hero.equip(item)
        self.save(hero)
        return item, hero

    def expedition(self, name, location_code, tactic_code):
        hero = self.get_hero(name)
        location = self.locations.get(location_code)
        tactic = self.tactics.get(tactic_code)
        if tactic is None:
            raise UnknownCodeError("Тактика", tactic_code)
        strategy, _, _ = tactic
        report = super().explore(hero, location, strategy())
        self.save(hero)
        self.expeditions[name].append((report, tactic_code))
        return report, hero

    def get_expeditions(self, name):
        self.get_hero(name)
        return self.expeditions.get(name, ())

    @staticmethod
    def inventory_item(hero, index):
        if not 0 <= index < len(hero.inventory):
            raise InventoryIndexError("Нет предмета с таким индексом")
        return hero.inventory[index]
