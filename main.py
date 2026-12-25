#!/usr/bin/env python3
"""
Classic UNO Game
=================
Play UNO against 1-3 computer opponents in your terminal.

Rules implemented:
 - 108 card deck: 4 colors x (0-9 numbers, Skip, Reverse, Draw Two) + Wild + Wild Draw Four
 - Match by color or number/symbol
 - Skip, Reverse, Draw Two, Wild, Wild Draw Four all work
 - Must say "UNO" (auto-announced) when down to 1 card
 - Draw card if you can't play (and may play it immediately if valid)
 - First to empty their hand wins the round; scoring across rounds optional
"""

import random
import sys
import time

COLORS = ["Red", "Yellow", "Green", "Blue"]
NUMBERS = [str(n) for n in range(10)]
ACTIONS = ["Skip", "Reverse", "Draw Two"]
WILDS = ["Wild", "Wild Draw Four"]

# ANSI colors for a nicer terminal look
ANSI = {
    "Red": "\033[91m",
    "Yellow": "\033[93m",
    "Green": "\033[92m",
    "Blue": "\033[94m",
    "Wild": "\033[95m",
    "reset": "\033[0m",
    "bold": "\033[1m",
    "dim": "\033[2m",
}


def colorize(text, color):
    code = ANSI.get(color, "")
    return f"{code}{text}{ANSI['reset']}" if code else text


class Card:
    __slots__ = ("color", "value")

    def __init__(self, color, value):
        self.color = color  # one of COLORS, or "Wild" for wild cards
        self.value = value  # number string, action name, or wild name

    def is_wild(self):
        return self.value in WILDS

    def is_action(self):
        return self.value in ACTIONS

    def matches(self, other, active_color=None):
        """Can this card be legally played on top of `other`?"""
        if self.is_wild():
            return True
        color_to_check = active_color if other.is_wild() else other.color
        return self.color == color_to_check or self.value == other.value

    def display_color(self):
        return self.color if not self.is_wild() else "Wild"

    def __str__(self):
        if self.is_wild():
            return colorize(self.value, "Wild")
        return colorize(f"{self.color} {self.value}", self.color)

    def short(self):
        """Compact representation for hand listings."""
        abbrev = {
            "Skip": "SKIP",
            "Reverse": "REV",
            "Draw Two": "+2",
            "Wild": "WILD",
            "Wild Draw Four": "WILD+4",
        }
        val = abbrev.get(self.value, self.value)
        if self.is_wild():
            return colorize(val, "Wild")
        return colorize(f"{self.color[0]}-{val}", self.color)


def build_deck():
    deck = []
    for color in COLORS:
        deck.append(Card(color, "0"))  # only one 0 per color in real UNO
        for n in NUMBERS[1:]:
            deck.append(Card(color, n))
            deck.append(Card(color, n))
        for action in ACTIONS:
            deck.append(Card(color, action))
            deck.append(Card(color, action))
    for _ in range(4):
        deck.append(Card("Wild", "Wild"))
        deck.append(Card("Wild", "Wild Draw Four"))
    random.shuffle(deck)
    return deck


class Player:
    def __init__(self, name, is_human=False):
        self.name = name
        self.is_human = is_human
        self.hand = []

    def has_uno(self):
        return len(self.hand) == 1

    def playable_cards(self, top_card, active_color):
        return [c for c in self.hand if c.matches(top_card, active_color)]


class UnoGame:
    def __init__(self, num_bots=2):
        self.deck = build_deck()
        self.discard = []
        self.players = [Player("You", is_human=True)]
        bot_names = ["Bot Alice", "Bot Ben", "Bot Cara"]
        for i in range(num_bots):
            self.players.append(Player(bot_names[i]))
        self.direction = 1  # 1 = clockwise, -1 = counter-clockwise
        self.current_idx = 0
        self.active_color = None
        self.pending_draw = 0  # accumulated draw count for stacked +2/+4 (house rule off by default)
        self.game_over = False
        self.winner = None

    # ---------- Setup ----------
    def deal(self):
        for _ in range(7):
            for p in self.players:
                p.hand.append(self.draw_card())
        # Flip first card; if it's an action/wild card, just set color sensibly
        first = self.draw_card()
        while first.is_wild():
            self.deck.append(first)
            random.shuffle(self.deck)
            first = self.draw_card()
        self.discard.append(first)
        self.active_color = first.color
        if first.value == "Reverse":
            self.direction *= -1
        elif first.value == "Skip":
            self.current_idx = self.next_idx()
        elif first.value == "Draw Two":
            nxt = self.next_idx()
            for _ in range(2):
                self.players[nxt].hand.append(self.draw_card())
            self.current_idx = self.next_idx(nxt)

    # ---------- Deck helpers ----------
    def draw_card(self):
        if not self.deck:
            self.reshuffle_discard()
        if not self.deck:
            # Extremely unlikely fallback: create a fresh deck
            self.deck = build_deck()
        return self.deck.pop()

    def reshuffle_discard(self):
        if len(self.discard) <= 1:
            return
        top = self.discard.pop()
        self.deck = self.discard
        self.discard = [top]
        random.shuffle(self.deck)
        print(colorize("\n(Reshuffling discard pile into draw pile...)\n", "dim"))

    # ---------- Turn order ----------
    def next_idx(self, frm=None, skip_extra=False):
        idx = self.current_idx if frm is None else frm
        n = len(self.players)
        idx = (idx + self.direction) % n
        return idx

    def advance_turn(self):
        self.current_idx = self.next_idx()

    # ---------- Display ----------
    def top_card(self):
        return self.discard[-1]

    def show_table(self, reveal_all=False):
        print("\n" + "-" * 60)
        top = self.top_card()
        print(f"Top card: {top}   (active color: {colorize(self.active_color, self.active_color)})")
        print(f"Draw pile: {len(self.deck)} cards left")
        print("-" * 60)
        for i, p in enumerate(self.players):
            marker = " <-- your turn" if i == self.current_idx and p.is_human else (" <-- turn" if i == self.current_idx else "")
            if p.is_human or reveal_all:
                hand_str = "  ".join(f"[{j}]{c.short()}" for j, c in enumerate(p.hand))
                print(f"{p.name} ({len(p.hand)} cards){marker}:\n   {hand_str}")
            else:
                print(f"{p.name} ({len(p.hand)} cards){marker}")
        print("-" * 60)

    # ---------- Core play ----------
    def play_card(self, player, card_idx, chosen_color=None):
        card = player.hand[card_idx]
        if not card.matches(self.top_card(), self.active_color):
            return False, "That card doesn't match the top card."

        player.hand.pop(card_idx)
        self.discard.append(card)

        if card.is_wild():
            if chosen_color not in COLORS:
                chosen_color = bot_choose_color(player)
            self.active_color = chosen_color
        else:
            self.active_color = card.color

        msg = f"{player.name} played {card}."
        if player.has_uno():
            msg += colorize("  UNO!", "bold")

        # Handle effects
        if card.value == "Skip":
            self.advance_turn()  # skip the next player
            msg += f" {self.players[self.current_idx].name} is skipped!"
        elif card.value == "Reverse":
            self.direction *= -1
            if len(self.players) == 2:
                # In 2-player, reverse acts like skip
                self.advance_turn()
            msg += " Direction reversed!"
        elif card.value == "Draw Two":
            self.advance_turn()
            victim = self.players[self.current_idx]
            for _ in range(2):
                victim.hand.append(self.draw_card())
            msg += f" {victim.name} draws 2 cards!"
        elif card.value == "Wild Draw Four":
            self.advance_turn()
            victim = self.players[self.current_idx]
            for _ in range(4):
                victim.hand.append(self.draw_card())
            msg += f" {victim.name} draws 4 cards!"

        print(colorize(msg, "bold"))

        if not player.hand:
            self.game_over = True
            self.winner = player
            return True, "win"

        self.advance_turn()
        return True, "ok"

    def force_draw(self, player, n=1):
        drawn = []
        for _ in range(n):
            c = self.draw_card()
            player.hand.append(c)
            drawn.append(c)
        return drawn


# ---------------------- AI logic ----------------------
def bot_choose_card(player, top, active_color):
    playable = player.playable_cards(top, active_color)
    if not playable:
        return None
    # Simple heuristic: prefer action cards, then highest-value number cards,
    # save wilds for when needed, prefer matching color we have most of.
    color_counts = {c: sum(1 for card in player.hand if card.color == c) for c in COLORS}

    def score(card):
        if card.value == "Wild Draw Four":
            base = 5
        elif card.value == "Draw Two":
            base = 4
        elif card.value in ("Skip", "Reverse"):
            base = 3
        elif card.value == "Wild":
            base = 1
        else:
            base = 2  # plain number cards played eagerly to keep hand low on useful colors
        # Ties are broken in favour of the color the bot holds most of.
        return base + 0.1 * color_counts.get(card.color, 0)

    playable.sort(key=score, reverse=True)
    return playable[0]


def bot_choose_color(player):
    color_counts = {c: 0 for c in COLORS}
    for card in player.hand:
        if not card.is_wild():
            color_counts[card.color] += 1
    return max(color_counts, key=color_counts.get) if any(color_counts.values()) else random.choice(COLORS)


# ---------------------- Human interaction ----------------------
def human_turn(game, player):
    top = game.top_card()
    playable_idxs = [i for i, c in enumerate(player.hand) if c.matches(top, game.active_color)]

    if not playable_idxs:
        print("You have no playable cards. Drawing one...")
        drawn = game.force_draw(player, 1)[0]
        print(f"You drew: {drawn}")
        if drawn.matches(top, game.active_color):
            choice = input("Play it now? (y/n): ").strip().lower()
            if choice == "y":
                idx = len(player.hand) - 1
                color = None
                if drawn.is_wild():
                    color = ask_color()
                game.play_card(player, idx, color)
                return
        print("Turn passes.")
        game.advance_turn()
        return

    while True:
        raw = input(f"Choose a card to play {playable_idxs} (or 'd' to draw, 'h' for hand): ").strip().lower()
        if raw == "h":
            hand_str = "  ".join(f"[{j}]{c.short()}" for j, c in enumerate(player.hand))
            print(hand_str)
            continue
        if raw == "d":
            drawn = game.force_draw(player, 1)[0]
            print(f"You drew: {drawn}")
            if drawn.matches(top, game.active_color):
                choice = input("Play it now? (y/n): ").strip().lower()
                if choice == "y":
                    idx = len(player.hand) - 1
                    color = None
                    if drawn.is_wild():
                        color = ask_color()
                    game.play_card(player, idx, color)
                    return
            print("Turn passes.")
            game.advance_turn()
            return
        try:
            idx = int(raw)
        except ValueError:
            print("Invalid input.")
            continue
        if idx not in playable_idxs:
            print("That card isn't playable right now.")
            continue
        color = None
        if player.hand[idx].is_wild():
            color = ask_color()
        ok, status = game.play_card(player, idx, color)
        if not ok:
            print(status)
            continue
        return


def ask_color():
    print("Choose a color: " + ", ".join(f"{i}:{colorize(c, c)}" for i, c in enumerate(COLORS)))
    while True:
        raw = input("Color number: ").strip()
        try:
            i = int(raw)
            if 0 <= i < len(COLORS):
                return COLORS[i]
        except ValueError:
            pass
        print("Invalid choice.")


# ---------------------- Main game loop ----------------------
def main():
    print(colorize("=" * 60, "bold"))
    print(colorize("                   CLASSIC UNO", "bold"))
    print(colorize("=" * 60, "bold"))
    try:
        num_bots = input("How many computer opponents? (1-3, default 2): ").strip()
        num_bots = int(num_bots) if num_bots else 2
        num_bots = max(1, min(3, num_bots))
    except ValueError:
        num_bots = 2

    game = UnoGame(num_bots=num_bots)
    game.deal()

    print(f"\nDealt 7 cards to each of {len(game.players)} players. First card: {game.top_card()}\n")
    time.sleep(0.5)

    while not game.game_over:
        player = game.players[game.current_idx]
        game.show_table()

        if player.is_human:
            human_turn(game, player)
        else:
            time.sleep(0.6)
            top = game.top_card()
            card = bot_choose_card(player, top, game.active_color)
            if card is None:
                drawn = game.force_draw(player, 1)[0]
                print(f"{player.name} draws a card.")
                if drawn.matches(top, game.active_color):
                    idx = player.hand.index(drawn)
                    color = bot_choose_color(player) if drawn.is_wild() else None
                    game.play_card(player, idx, color)
                else:
                    game.advance_turn()
            else:
                idx = player.hand.index(card)
                color = bot_choose_color(player) if card.is_wild() else None
                game.play_card(player, idx, color)

        if game.game_over:
            break

    print("\n" + "=" * 60)
    print(colorize(f"  {game.winner.name} wins the game!", "bold"))
    print("=" * 60)
    print("\nFinal hand sizes:")
    for p in game.players:
        print(f"  {p.name}: {len(p.hand)} cards")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nGame interrupted. Thanks for playing!")
        sys.exit(0)