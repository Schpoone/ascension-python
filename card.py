from __future__ import annotations
from abc import ABC, abstractmethod
from copy import deepcopy
from enum import StrEnum
import random
import tomllib

CARDS_TOML_PATH = "cards.toml"

class Faction(StrEnum):
    ENLIGHTENED = "Enlightened"
    LIFEBOUND = "Lifebound"
    MECHANA = "Mechana"
    VOID = "Void"


class CardType(StrEnum):
    HERO = "Hero"
    CONSTRUCT = "Construct"
    MONSTER = "Monster"


class Card(ABC):
    name: str
    cost: int
    honor: int
    copies: int  # 0 means infinite copies
    faction: Faction | None
    card_type: CardType
    description: str | None
    flavor_text: str | None

    def __init__(self):
        card_info: dict[str, int | str] = dict()
        with open(CARDS_TOML_PATH, "rb") as f:
            toml_data = tomllib.load(f)
            card_info = toml_data.get(self.__class__.__name__)
        self.name = card_info["name"]
        self.cost = card_info.get("cost", 0)
        self.honor = card_info.get("honor", 0)
        self.copies = card_info.get("copies", 0)

        card_type = card_info["type"]
        faction_and_type = card_type.split()
        if len(faction_and_type) == 1:
            # Monsters or common cards
            self.faction = None
        elif len(faction_and_type) == 2:
            faction, card_type = faction_and_type
            match faction:
                case "Enlightened":
                    self.faction = Faction.ENLIGHTENED
                case "Lifebound":
                    self.faction = Faction.LIFEBOUND
                case "Mechana":
                    self.faction = Faction.MECHANA
                case "Void":
                    self.faction = Faction.VOID
                case _:
                    raise RuntimeError(f"Failed to parse card faction: {card_info}")
        else:
            raise RuntimeError(
                f"Card type has 0 words or more than 2 words: {card_info}"
            )

        match card_type:
            case "Hero":
                self.card_type = CardType.HERO
            case "Construct":
                self.card_type = CardType.CONSTRUCT
            case "Monster":
                self.card_type = CardType.MONSTER
            case _:
                raise RuntimeError(f"Failed to parse card type: {card_info}")

        self.description = card_info.get("description")
        self.flavor_text = card_info.get("flavor_text")

    def __str__(self):
        card_type_label = (
            f"{self.faction} {self.card_type}" if self.faction else self.card_type
        )
        return f"\t{self.name} (Cost: {self.cost}) [{card_type_label}]\n\t\t{self.description}"

    @abstractmethod
    def play(self, manager: "GameManager", player: "Player"):
        pass


class Apprentice(Card):
    def play(self, manager, player):
        player.current_runes += 1


class Militia(Card):
    def play(self, manager, player):
        player.current_power += 1


class Mystic(Card):
    def play(self, manager, player):
        player.current_runes += 2


class HeavyInfantry(Card):
    def play(self, manager, player):
        player.current_power += 2


class Cultist(Card):
    def play(self, manager, player):
        player.current_honor += 1
        manager.global_honor_pool -= 1


class ArhaInitiate(Card):
    def play(self, manager, player):
        player.draw(1)


class CetraWeaverOfStars(Card):
    def play(self, manager, player):
        print("Which hero do you want to acquire without cost (0-5)?")
        for card in manager.center_row:
            print(card)
        try:
            arg = int(input("> "))
            if arg < 0 or arg >= 6:
                print("Invalid argument")
                self.play(manager, player)
                return
            card = manager.center_row[arg]
            if card.card_type == CardType.HERO:
                card = manager.acquire_center_card(arg)
                player.draw_pile.append(card)
            else:
                print("Not a hero")
                self.play(manager, player)
        except ValueError:
            print("Invalid argument")
            self.play(manager, player)


class AvatarGolem(Card):
    def play(self, manager, player):
        player.current_power += 2
        player.current_honor += len(set(card.faction for card in player.construct_tray))


class ArbiterOfThePrecipice(Card):
    def play(self, manager, player):
        player.draw(2)
        print(f"Which card should be banished (0-{len(player.hand)}?")
        for card in player.hand:
            print(card)
        try:
            arg = int(input("> "))
            if arg < 0 or arg >= len(player.hand):
                print("Invalid argument")
                self.play(manager, player)
                return
            card = player.hand.pop(arg)
            manager.void_pile.append(card)
        except ValueError:
            print("Invalid argument")
            self.play(manager, player)


class Muramasa(Card):
    def play(self, manager, player):
        player.construct_tray.append(self) # TODO: Figure out how to trigger constructs


def initialize_deck_from_toml() -> list[Card]:
    deck = list()
    with open(CARDS_TOML_PATH, "rb") as f:
        toml_data = tomllib.load(f)
        for card, card_info in toml_data.items():
            # Find the class definition based on the TOML section title
            card_class_ref = globals().get(card)
            assert card_class_ref is not None, f"Failed to find Card class {card}"

            # Instantiate the card to figure out how many copies we need to add to the deck
            card_inst: Card = card_class_ref()

            # Add the appropriate number of copies to the deck
            for _ in range(card_inst.copies):
                deck.append(deepcopy(card_inst))

    # Shuffle the deck
    random.shuffle(deck)

    return deck
