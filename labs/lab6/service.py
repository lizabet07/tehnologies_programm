from labs.lab4.kits import HeroClass
from labs.lab4.persistent_game import PersistentGameFacade

from .mapper import ApiMapper
from .requests import CreateHeroRequest, ExpeditionRequest, InventoryRequest, PurchaseRequest
from .responses import EquipmentChangeResponse, TacticResponse, TradeResponse


class GameApiService:
    def __init__(self, game: PersistentGameFacade):
        self.game = game
        self.mapper = ApiMapper(game)

    def heroes(self):
        return [self.mapper.to_hero_response(hero) for hero in self.game.heroes.all()]

    def hero(self, name: str):
        return self.mapper.to_hero_response(self.game.get_hero(name))

    def create_hero(self, request: CreateHeroRequest):
        hero = self.game.create_hero(request.name, request.hero_class_code)
        return self.mapper.to_hero_response(hero)

    def hero_classes(self):
        return [self.mapper.to_hero_class_response(hero_class) for hero_class in HeroClass]

    def locations(self):
        return [self.mapper.to_location_response(location) for location in self.game.locations.all]

    def tactics(self):
        return [
            TacticResponse(code=code, name=name, description=description)
            for code, (_, name, description) in self.game.tactics.items()
        ]

    def shop(self):
        return [self.mapper.to_item_response(item) for item in self.game.merchant.showcase]

    def buy(self, name: str, request: PurchaseRequest):
        item, hero = self.game.purchase(name, request.item_code)
        return TradeResponse(
            item=self.mapper.to_item_response(item), gold_change=-item.price,
            hero=self.mapper.to_hero_response(hero),
        )

    def sell(self, name: str, request: InventoryRequest):
        item, price, hero = self.game.sell(name, request.inventory_index)
        return TradeResponse(
            item=self.mapper.to_item_response(item), gold_change=price,
            hero=self.mapper.to_hero_response(hero),
        )

    def equip(self, name: str, request: InventoryRequest):
        item, hero = self.game.equip(name, request.inventory_index)
        return EquipmentChangeResponse(
            item=self.mapper.to_item_response(item), hero=self.mapper.to_hero_response(hero),
        )

    def explore(self, name: str, request: ExpeditionRequest):
        report, hero = self.game.expedition(name, request.location_code, request.tactic_code)
        return self.mapper.to_expedition_result_response(report, request.tactic_code, hero)

    def journal(self, name: str):
        return [
            self.mapper.to_expedition_response(report, tactic_code)
            for report, tactic_code in self.game.get_expeditions(name)
        ]
