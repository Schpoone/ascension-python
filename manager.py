from player import Player
from card import Card, initialize_deck_from_toml

class GameManager:
    num_players: int = 0
    players: list[Player]
    cur_player_idx: int = 0
    global_honor_pool: int = 0
    num_round: int = 0
    center_row: list[Card | None]
    draw_pile: list[Card]
    void_pile: list[Card]

    def __init__(self):
        # Configure number of players
        self.num_players = int(input("Number of players? (2 - 4): "))

        # Initialize players
        self.players = list(Player() for _ in range(self.num_players))

        # Initialize global honor pool based on number of players
        match self.num_players:
            case 2:
                self.global_honor_pool = 60
            case 3:
                self.global_honor_pool = 90
            case 4:
                self.global_honor_pool = 120
            case _:
                raise RuntimeError("Invalid number of players")

        # Initialize draw and void piles
        self.draw_pile = initialize_deck_from_toml()
        self.void_pile = list()

        # Draw 6 cards from the deck into the center row
        self.center_row = list(self.draw_pile.pop() for _ in range(6))

    def acquire_center_card(self, idx: int) -> Card:
        """Removes the center card at the given index and replaces it from the draw pile"""
        card = self.center_row[idx]
        self.center_row[idx] = self.draw_pile.pop() if self.draw_pile else None
        return card

    def run_game(self):
        # Game loop
        while True:
            self.num_round += 1
            self.cur_player_idx = 0
            print(f"Round {self.num_round}")
            while self.cur_player_idx < self.num_players:
                print(f"Player {self.cur_player_idx + 1}'s Turn")
                self.players[self.cur_player_idx].play_turn(self)
                self.cur_player_idx += 1
            if self.global_honor_pool < 0:
                break

        # Display player honor totals
        print("Total Honor")
        print("-----------")
        player_honor_totals = map(
            lambda player: player.count_total_honor(), self.players
        )
        winning_player_idx, winning_player_honor = 0, -1
        for i, honor in enumerate(player_honor_totals):
            print(f"Player {i + 1}: {honor}")
            if honor >= winning_player_honor:
                winning_player_idx = i
                winning_player_honor = honor

        # Print winning player (ties are resolved by the last player to start)
        print(f"\nPlayer {winning_player_idx + 1} wins!")

        print("\nThanks for playing!")
