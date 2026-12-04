from __future__ import annotations

from .combat import Combatant, Hit
from .items import Armor, Item, Weapon
from .kits import HeroClass, StarterKitFactory


class InsufficientGoldError(ValueError):
    pass


MAX_NAME_LENGTH = 20
STARTING_GOLD = 50
HEALTH_PER_LEVEL = 15
DAMAGE_PER_LEVEL = 3
EXPERIENCE_PER_LEVEL = 100


class Hero(Combatant):

    # героя создают только через строителя: Hero.Builder()...build(),
    # поэтому конструктор принимает в себя билдера, из которого и берет значения полей
    def __init__(self, builder: Hero.Builder) -> None:
        self._name: str = builder.name
        self._hero_class: HeroClass = builder.hero_class
        self._level = builder.level
        self._experience = builder.experience
        self._gold = builder.gold
        self._weapon: Weapon = builder.weapon
        self._armor: Armor = builder.armor
        self._inventory: list[Item] = list(builder.inventory)
        self.achievements: list[str] = list(builder.achievements)
        self._health = self.max_health if builder.health is None else builder.health

    # внутренний класс билдер - чтобы удобно и безопасно создавать героев
    class Builder:

        def __init__(self) -> None:
            self.health: int | None = None
            self.name: str | None = None
            self.hero_class: HeroClass | None = None
            self.weapon: Weapon | None = None
            self.armor: Armor | None = None
            # необязательные поля сразу получают значения по умолчанию
            self.level = 1
            self.gold = STARTING_GOLD
            self.experience = 0
            self.inventory = []
            self.achievements = []

        def set_name(self, name: str) -> Hero.Builder:
            self.name = name
            return self

        def set_hero_class(self, hero_class: HeroClass) -> Hero.Builder:
            self.hero_class = hero_class
            return self

        def set_weapon(self, weapon: Weapon) -> Hero.Builder:
            self.weapon = weapon
            return self

        def set_armor(self, armor: Armor) -> Hero.Builder:
            self.armor = armor
            return self

        # берет оружие и броню из стартового набора
        def set_starter_kit(self, starter_kit: StarterKitFactory) -> Hero.Builder:
            self.weapon = starter_kit.create_weapon()
            self.armor = starter_kit.create_armor()
            return self

        def set_health(self, health: int | None) -> Hero.Builder:
            self.health = health
            return self

        def set_level(self, level: int) -> Hero.Builder:
            self.level = level
            return self

        def set_gold(self, gold: int) -> Hero.Builder:
            self.gold = gold
            return self

        def set_experience(self, experience: int) -> Hero.Builder:
            if experience < 0:
                raise ValueError("Опыт не может быть отрицательным")
            self.experience = experience
            return self

        def set_inventory(self, inventory: list[Item]) -> Hero.Builder:
            self.inventory = list(inventory)
            return self

        def set_achievements(self, achievements: list[str]) -> Hero.Builder:
            self.achievements = list(dict.fromkeys(achievements))
            return self

        # перед созданием героя проверяем, что все обязательные поля заполнены корректно
        def build(self) -> Hero:
            if self.name is None or not self.name.strip():
                raise ValueError("У героя должно быть имя")
            if len(self.name) > MAX_NAME_LENGTH:
                raise ValueError(f"Имя героя не может быть длиннее {MAX_NAME_LENGTH} символов")
            if self.hero_class is None:
                raise ValueError("Не выбран класс героя")
            if self.weapon is None or self.armor is None:
                raise ValueError("Герою нужны оружие и броня")
            if self.level < 1:
                raise ValueError("Уровень героя не может быть меньше 1")
            if self.gold < 0:
                raise ValueError("Золота не может быть меньше нуля")

            return Hero(self)

    def roll_damage(self) -> Hit:
        hit = self._weapon.roll_damage()
        return Hit(hit.damage + self.level_damage_bonus, hit.critical)

    @property
    def level_damage_bonus(self) -> int:
        return (self._level - 1) * DAMAGE_PER_LEVEL

    def receive_hit(self, damage: int) -> int:
        reduced_damage = round(damage * (1 - self._armor.defense))
        # хотя бы единицу урона броня пропускает всегда
        dealt = max(1, reduced_damage)
        self._health = max(0, self._health - dealt)
        return dealt

    def is_alive(self) -> bool:
        return self._health > 0

    # поведение героя между экспедициями

    # перед каждой экспедицией герой успевает отдохнуть
    def restore_health(self) -> None:
        self._health = self.max_health

    # начисляет опыт, возвращает количество полученных уровней
    def gain_experience(self, amount: int) -> int:
        self._experience += amount
        levels_gained = 0
        while self._experience >= self.experience_to_next_level:
            self._experience -= self.experience_to_next_level
            self._level += 1
            levels_gained += 1

        return levels_gained

    def add_gold(self, amount: int) -> None:
        self._gold += amount

    def spend_gold(self, amount: int) -> None:
        if amount > self._gold:
            raise InsufficientGoldError(f"Не хватает золота: нужно {amount}, есть {self._gold}")

        self._gold -= amount

    def add_item(self, item: Item) -> None:
        self._inventory.append(item)

    def remove_item(self, item: Item) -> None:
        if item not in self._inventory:
            raise ValueError(f"В инвентаре нет предмета {item.name}")

        self._inventory.remove(item)

    # экипирует предмет из инвентаря, снятый предмет возвращается в инвентарь
    def equip(self, item: Item) -> None:
        if isinstance(item, Weapon):
            self.remove_item(item)
            self._inventory.append(self._weapon)
            self._weapon = item
        elif isinstance(item, Armor):
            self.remove_item(item)
            self._inventory.append(self._armor)
            self._armor = item
        else:
            raise ValueError(f"Предмет нельзя экипировать: {item.name}")

    # свойства только для чтения

    @property
    def code(self) -> str:
        return self._hero_class.code

    @property
    def name(self) -> str:
        return self._name

    @property
    def health(self) -> int:
        return self._health

    @property
    def max_health(self) -> int:
        return self._hero_class.base_health + (self._level - 1) * HEALTH_PER_LEVEL

    @property
    def hero_class(self) -> HeroClass:
        return self._hero_class

    @property
    def level(self) -> int:
        return self._level

    @property
    def experience(self) -> int:
        return self._experience

    @property
    def experience_to_next_level(self) -> int:
        return self._level * EXPERIENCE_PER_LEVEL

    @property
    def gold(self) -> int:
        return self._gold

    @property
    def weapon(self) -> Weapon:
        return self._weapon

    @property
    def armor(self) -> Armor:
        return self._armor

    @property
    def inventory(self) -> tuple[Item, ...]:
        return tuple(self._inventory)
