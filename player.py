import random
from enum import StrEnum

from card import Card, CardType, Apprentice, Militia, Mystic, HeavyInfantry, Cultist


class Commands(StrEnum):
    PLAY_CARD = "play"
    BUY_CARD = "buy"
    KILL_CARD = "kill"
    END_TURN = "end"


class Player:
    draw_pile: list[Card]
    hand: list[Card]
    action_area: list[Card]
    discard_pile: list[Card]
    construct_tray: list[Card]
    current_runes: int = 0
    current_power: int = 0
    current_honor: int = 0

    def __init__(self):
        self.draw_pile = list()
        self.hand = list()
        self.action_area = list()
        self.discard_pile = list()
        self.construct_tray = list()
        for _ in range(8):
            self.draw_pile.append(Apprentice())
        for _ in range(2):
            self.draw_pile.append(Militia())

        random.shuffle(self.draw_pile)
        self.draw(5)

    def draw(self, num_cards: int):
        """Draw the given number of cards directly into the hand"""
        drawn_cards = list()
        while len(drawn_cards) < num_cards:
            if self.draw_pile:
                drawn_cards.append(self.draw_pile.pop())
            else:
                if not self.discard_pile:
                    break
                self.draw_pile = self.discard_pile
                random.shuffle(self.draw_pile)
                self.discard_pile = list()

        self.hand.extend(drawn_cards)

    def display_board_state(self, manager: "GameManager"):
        # Display current resources
        print(f"Current Runes: {self.current_runes}")
        print(f"Current Power: {self.current_power}")
        print(f"Current Honor: {self.current_honor}")
        print(f"Current Global Honor Pool: {manager.global_honor_pool}")

        # Display center row
        print("Center row:")
        for card in manager.center_row:
            print(card)

        # Display current constructs
        print("Your active contructs:")
        for card in self.construct_tray:
            print(card)

        # Display action area
        print("Action area:")
        for card in self.action_area:
            print(card)

        # Display current hand
        print("Current hand:")
        for card in self.hand:
            print(card)

    def handle_command(self, manager: "GameManager") -> tuple[Commands, int | None]:
        print("Choices:")
        print("\tplay")
        print("\t\tPlay a card")
        print("\tbuy")
        print("\t\tBuy a card from the center row")
        print("\tkill")
        print("\t\tKill a monster in the center row")
        print("\tend")
        print("\t\tEnd turn")
        cmd = input("> ")
        match cmd:
            case Commands.PLAY_CARD:
                if not self.hand:
                    print("No cards left in hand to play")
                    return self.handle_command(manager)
                for idx, card in enumerate(self.hand):
                    print(f"(Index: {idx}) {card}")
                print(f"Which card (0-{len(self.hand) - 1})?")
                try:
                    arg = int(input("> "))
                except ValueError:
                    print("Invalid argument")
                    return self.handle_command(manager)
                if arg < 0 or arg >= len(self.hand):
                    print("Invalid argument")
                    return self.handle_command(manager)
                return Commands.PLAY_CARD, arg
            case Commands.BUY_CARD:
                choices = [Mystic(), HeavyInfantry()] + manager.center_row
                for idx, card in enumerate(choices):
                    print(f"(Index: {idx}) {card}")
                print(f"Which card (0-{len(choices) - 1})?")
                try:
                    arg = int(input("> "))
                except ValueError:
                    print("Invalid argument")
                    return self.handle_command(manager)
                if arg < 0 or arg >= len(choices):
                    print("Invalid argument")
                    return self.handle_command(manager)
                card = choices[arg]
                if card.card_type == CardType.MONSTER:
                    print("Cannot buy a monster")
                    return self.handle_command(manager)
                if card.cost > self.current_runes:
                    print("Not enough runes")
                    return self.handle_command(manager)
                return Commands.BUY_CARD, arg
            case Commands.KILL_CARD:
                choices = [Cultist()] + manager.center_row
                for idx, card in enumerate(choices):
                    print(f"(Index: {idx}) {card}")
                print(f"Which card (0-{len(choices) - 1})?")
                try:
                    arg = int(input("> "))
                except ValueError:
                    print("Invalid argument")
                    return self.handle_command(manager)
                if arg < 0 or arg >= len(choices):
                    print("Invalid argument")
                    return self.handle_command(manager)
                card = choices[arg]
                if card.card_type != CardType.MONSTER:
                    print("Cannot kill a non-monster")
                    return self.handle_command(manager)
                if card.cost > self.current_power:
                    print("Not enough power")
                    return self.handle_command(manager)
                return Commands.KILL_CARD, arg
            case Commands.END_TURN:
                return Commands.END_TURN, None
            case _:
                print("Invalid choice")
                return self.handle_command(manager)

    def play_turn(self, manager: "GameManager"):
        # Reset resources from any previous turn
        self.current_runes = 0
        self.current_power = 0

        while True:
            self.display_board_state(manager)

            # Prompt, parse, and validate user command
            cmd, arg = self.handle_command(manager)
            match cmd:
                case Commands.PLAY_CARD:
                    # When playing a card, run the card's action
                    card = self.hand.pop(arg)
                    card.play(manager, self)
                    self.action_area.append(card)
                case Commands.BUY_CARD:
                    choices = [Mystic(), HeavyInfantry()] + manager.center_row
                    card = choices[arg]
                    self.current_runes -= card.cost
                    self.discard_pile.append(card)
                    if arg >= 2:
                        manager.center_row[arg - 2] = manager.draw_pile.pop()
                case Commands.KILL_CARD:
                    choices = [Cultist()] + manager.center_row
                    card = choices[arg]
                    self.current_power -= card.cost
                    card.play(manager, self)
                    if arg >= 1:
                        manager.void_pile.append(card)
                        manager.center_row[arg - 1] = manager.draw_pile.pop()
                case Commands.END_TURN:
                    # Discard all cards in hand and action area at the end of the turn
                    self.discard_pile.extend(self.hand)
                    self.hand.clear()
                    self.discard_pile.extend(self.action_area)
                    self.action_area.clear()

                    # Draw 5 new cards from deck
                    self.draw(5)
                    return

    def count_total_honor(self) -> int:
        all_cards = self.draw_pile + self.hand + self.discard_pile + self.construct_tray
        return sum(map(lambda card: card.honor, all_cards)) + self.current_honor
