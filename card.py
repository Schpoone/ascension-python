from __future__ import annotations
from abc import ABC
from typing import Protocol
from copy import deepcopy
from enum import StrEnum
import random
import tomllib

import utils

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


class Playable(Protocol):
    def play(self, manager: "GameManager", player: "Player"):
        pass


class UsableConstruct(Protocol):
    def use(self, manager: "GameManager", player: "Player"):
        """Indicates that the construct can be manually used to trigger some effect"""
        pass


class TriggerableConstruct(Protocol):
    def maybe_trigger(self, manager: "GameManager", player: "Player", cmd: "Commands", card: Card | None):
        """Trigger the construct if applicable

        This is called right after every command made by the player.

        Check if the construct should be triggered
        and perform the appropriate actions if so.
        """
        pass

    def reset(self):
        """Called at the end of a turn to reset the construct's state"""
        pass


class Card(ABC, Playable):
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
        choices = [Mystic(), HeavyInfantry()] + manager.center_row
        choice = utils.get_card_choice(
            choices, "Which hero do you want to acquire without cost?"
        )
        card = choices[choice]
        if card.card_type == CardType.HERO:
            if choice >= 2:
                card = manager.acquire_center_card(choice)
            player.draw_pile.append(card)
        else:
            print("Not a hero")
            self.play(manager, player)


class AvatarGolem(Card):
    def play(self, manager, player):
        player.current_power += 2
        player.current_honor += len(set(card.faction for card in player.construct_tray))


class ArbiterOfThePrecipice(Card):
    def play(self, manager, player):
        player.draw(2)
        choice = utils.get_card_choice(
            player.hand, "Which card should be banished?"
        )
        card = player.hand.pop(choice)
        manager.void_pile.append(card)


class Muramasa(Card, TriggerableConstruct):
    triggered: bool = False

    def play(self, manager, player):
        player.construct_tray.append(self)

    def maybe_trigger(self, manager, player):
        if not self.triggered:
            player.current_power += 3
            self.triggered = True

    def reset(self):
        self.triggered = False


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
