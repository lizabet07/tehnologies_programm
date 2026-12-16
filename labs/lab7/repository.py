from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from labs.lab4.hero import Hero
from labs.lab4.patterns import HeroSnapshot

from .model import AchievementEntity, EnchantmentEntity, HeroEntity, HeroItemEntity


HERO_QUERY = select(HeroEntity).options(
    selectinload(HeroEntity.items).selectinload(HeroItemEntity.enchantments),
    selectinload(HeroEntity.achievements),
)


class SqlAlchemyHeroRepository:
    def __init__(self, engine, catalog):
        self.engine = engine
        self.snapshot = HeroSnapshot(catalog)

    def find(self, name: str) -> Hero | None:
        with Session(self.engine) as session:
            entity = session.scalar(HERO_QUERY.where(HeroEntity.name == name))
            return self._to_hero(entity) if entity is not None else None

    def all(self) -> list[Hero]:
        with Session(self.engine) as session:
            return [self._to_hero(entity) for entity in session.scalars(HERO_QUERY.order_by(HeroEntity.id))]

    def save(self, hero: Hero) -> None:
        data = self.snapshot.encode(hero)
        with Session(self.engine) as session, session.begin():
            entity = session.scalar(HERO_QUERY.where(HeroEntity.name == hero.name))
            if entity is None:
                entity = HeroEntity(name=hero.name)
                session.add(entity)
            else:
                entity.items.clear()
                entity.achievements.clear()
                session.flush()

            entity.class_code = data["class"]
            entity.hero_level = data["level"]
            entity.experience = data["experience"]
            entity.gold = data["gold"]
            entity.health = hero.health
            entity.items = [
                self._item(data["weapon"], "WEAPON"),
                self._item(data["armor"], "ARMOR"),
                *(self._item(item, "BACKPACK") for item in data["inventory"]),
            ]
            entity.achievements = [
                AchievementEntity(position=position, code=code)
                for position, code in enumerate(data["achievements"])
            ]

    @staticmethod
    def _item(data, slot):
        return HeroItemEntity(
            item_code=data["code"], slot=slot,
            enchantments=[
                EnchantmentEntity(enchantment_index=index, code=code)
                for index, code in enumerate(data["enchantments"])
            ],
        )

    def _to_hero(self, entity: HeroEntity) -> Hero:
        equipment = {}
        inventory = []
        for item in entity.items:
            data = {"code": item.item_code, "enchantments": [entry.code for entry in item.enchantments]}
            if item.slot == "BACKPACK":
                inventory.append(data)
            else:
                equipment[item.slot] = data
        return self.snapshot.decode({
            "name": entity.name,
            "class": entity.class_code,
            "level": entity.hero_level,
            "experience": entity.experience,
            "gold": entity.gold,
            "health": entity.health,
            "weapon": equipment["WEAPON"],
            "armor": equipment["ARMOR"],
            "inventory": inventory,
            "achievements": [entry.code for entry in entity.achievements],
        })
