from __future__ import annotations

def get_card_choice(choices: list["Card"], prompt: str) -> int:
    """Prompt the user to choose a card from a list of choices."""
    if not choices:
        print("Invalid option: No cards available.")
        return -1
    options_message = f" (0-{len(choices) - 1})" if len(choices) > 1 else " (0)"
    print(prompt + options_message)
    for idx, card in enumerate(choices):
        print(f"(Index: {idx}) {card}")
    while True:
        try:
            choice = int(input("> "))
            if 0 <= choice < len(choices):
                return choice
            print(f"Invalid choice. Please enter a number between 0 and {len(choices) - 1}.")
        except ValueError:
            print("Invalid input. Please enter a number.")
