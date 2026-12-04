from labs.lab4.hero import Hero
from labs.lab4.items import Armor, Bow, Item, Staff, Weapon
from labs.lab4.kits import HeroClass
from labs.lab4.patterns import StrategyFighter
from labs.lab4.persistent_game import PersistentGameFacade
from labs.lab4.world import ExpeditionReport, Location

from . import responses as dto


ACHIEVEMENTS = {
    "Первая кровь": ("first-blood", "Победить в бою."),
    "Драконоборец": ("dragon-slayer", "Победить дракона."),
    "Счастливчик": ("lucky", "Найти зачарованный предмет."),
    "Ветеран": ("veteran", "Достичь пятого уровня."),
}


class ApiMapper:
    def __init__(self, game: PersistentGameFacade):
        self.game = game

    def to_item_response(self, item: Item) -> dto.ItemResponse:
        damage = item.damage if isinstance(item, Weapon) else None
        return dto.ItemResponse(
            code=item.code, name=item.name, description=item.description,
            type="weapon" if isinstance(item, Weapon) else "armor",
            price=item.price, sell_price=self.game.merchant.sell_price(item),
            damage=damage,
            min_damage=item.min_damage if isinstance(item, Staff) else damage,
            max_damage=item.max_damage if isinstance(item, Staff) else damage,
            critical_chance=item.critical_chance if isinstance(item, Bow) else None,
            defense=item.defense if isinstance(item, Armor) else None,
            enchantments=[dto.EnchantmentResponse.model_validate(e) for e in item.enchantments],
        )

    def to_hero_class_response(self, hero_class: HeroClass) -> dto.HeroClassResponse:
        kit = hero_class.starter_kit(self.game.catalog)
        return dto.HeroClassResponse(
            code=hero_class.code, name=hero_class.display_name, base_health=hero_class.base_health,
            evasion=StrategyFighter.evasion, barrier=StrategyFighter.barrier,
            starter_kit=[self.to_item_response(item) for item in (kit.create_weapon(), kit.create_armor())],
        )

    def to_location_response(self, location: Location) -> dto.LocationResponse:
        return dto.LocationResponse(
            code=location.code, name=location.display_name, recommended_level=location.recommended_level,
        )

    def to_hero_response(self, hero: Hero) -> dto.HeroResponse:
        hero_class = hero.hero_class
        return dto.HeroResponse(
            name=hero.name, hero_class_code=hero_class.code, hero_class_name=hero_class.display_name,
            level=hero.level, level_damage_bonus=hero.level_damage_bonus,
            evasion=StrategyFighter.evasion, barrier=StrategyFighter.barrier,
            health=hero.health, max_health=hero.max_health, experience=hero.experience,
            experience_to_next_level=hero.experience_to_next_level, gold=hero.gold,
            weapon=self.to_item_response(hero.weapon), armor=self.to_item_response(hero.armor),
            inventory=[
                dto.InventoryEntryResponse(inventory_index=index, item=self.to_item_response(item))
                for index, item in enumerate(hero.inventory)
            ],
            achievements=[
                dto.AchievementResponse(code=code, name=name, description=description)
                for name in hero.achievements
                for code, description in [ACHIEVEMENTS[name]]
            ],
        )

    def to_expedition_response(self, report: ExpeditionReport, tactic_code: str) -> dto.ExpeditionResponse:
        battle = report.battle
        events = [
            dto.BattleEventResponse(
                round=e.round, type=e.type.value, source=e.source.value, target=e.target.value,
                amount=e.amount, target_health_after=e.target_health_after,
            )
            for e in battle.events
        ]
        rewards = report.rewards
        return dto.ExpeditionResponse(
            seed=str(report.seed), location_code=report.location_code, tactic_code=tactic_code,
            battle=dto.BattleResponse(
                hero=dto.ParticipantResponse.model_validate(battle.hero),
                enemy=dto.ParticipantResponse.model_validate(battle.enemy),
                outcome=battle.outcome.value, events=events,
            ),
            rewards=dto.RewardsResponse(
                experience=rewards.experience, gold=rewards.gold, levels_gained=rewards.levels_gained,
                loot=[self.to_item_response(rewards.loot)] if rewards.loot else [],
            ),
        )

    def to_expedition_result_response(
        self, report: ExpeditionReport, tactic_code: str, hero: Hero,
    ) -> dto.ExpeditionResultResponse:
        return dto.ExpeditionResultResponse(
            expedition=self.to_expedition_response(report, tactic_code),
            hero=self.to_hero_response(hero),
        )
