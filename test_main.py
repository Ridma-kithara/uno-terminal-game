import random
import unittest
from collections import Counter
from unittest.mock import patch

import main as uno


def make_game(player_count=2):
    game = uno.UnoGame(num_bots=player_count - 1)
    game.deck = [uno.Card("Blue", "7") for _ in range(20)]
    game.discard = [uno.Card("Red", "5")]
    game.active_color = "Red"
    game.current_idx = 0
    return game


class DeckTests(unittest.TestCase):
    def test_deck_has_108_cards_and_correct_distribution(self):
        random.seed(1)
        deck = uno.build_deck()
        self.assertEqual(len(deck), 108)
        self.assertEqual(Counter((c.color, c.value) for c in deck)[("Red", "0")], 1)
        self.assertEqual(Counter((c.color, c.value) for c in deck)[("Red", "5")], 2)
        self.assertEqual(Counter((c.color, c.value) for c in deck)[("Blue", "Skip")], 2)
        self.assertEqual(Counter((c.color, c.value) for c in deck)[("Wild", "Wild")], 4)
        self.assertEqual(Counter((c.color, c.value) for c in deck)[("Wild", "Wild Draw Four")], 4)
        for color in uno.COLORS:
            self.assertEqual(sum(1 for c in deck if c.color == color), 25)


class CardTests(unittest.TestCase):
    def test_matches_color_number_and_wild(self):
        red5 = uno.Card("Red", "5")
        self.assertTrue(red5.matches(uno.Card("Red", "9"), "Red"))
        self.assertFalse(red5.matches(uno.Card("Blue", "9"), "Blue"))
        self.assertTrue(uno.Card("Blue", "5").matches(red5, "Red"))
        self.assertTrue(uno.Card("Wild", "Wild").matches(red5, "Red"))
        self.assertTrue(uno.Card("Green", "3").matches(uno.Card("Wild", "Wild"), "Green"))
        self.assertFalse(uno.Card("Green", "3").matches(uno.Card("Wild", "Wild"), "Red"))


class PlayCardTests(unittest.TestCase):
    def test_rejects_card_that_does_not_match(self):
        game = make_game(2)
        player = game.players[0]
        player.hand = [uno.Card("Green", "2")]
        ok, msg = game.play_card(player, 0)
        self.assertFalse(ok)
        self.assertEqual(len(player.hand), 1)

    def test_skip_skips_next_player(self):
        game = make_game(3)
        player = game.players[0]
        player.hand = [uno.Card("Red", "Skip"), uno.Card("Blue", "1")]
        ok, status = game.play_card(player, 0)
        self.assertTrue(ok)
        self.assertEqual(status, "ok")
        self.assertEqual(game.current_idx, 2)
        self.assertEqual(game.active_color, "Red")

    def test_reverse_direction_three_and_two_players(self):
        game = make_game(3)
        player = game.players[0]
        player.hand = [uno.Card("Red", "Reverse"), uno.Card("Blue", "1")]
        game.play_card(player, 0)
        self.assertEqual(game.direction, -1)
        self.assertEqual(game.current_idx, 2)

        game2 = make_game(2)
        p = game2.players[0]
        p.hand = [uno.Card("Red", "Reverse"), uno.Card("Blue", "1")]
        game2.play_card(p, 0)
        self.assertEqual(game2.direction, -1)
        self.assertEqual(game2.current_idx, 0)

    def test_draw_two_gives_two_cards_and_skips_victim(self):
        game = make_game(3)
        player = game.players[0]
        victim = game.players[1]
        victim.hand = []
        player.hand = [uno.Card("Red", "Draw Two"), uno.Card("Blue", "1")]
        deck_before = len(game.deck)
        game.play_card(player, 0)
        self.assertEqual(len(victim.hand), 2)
        self.assertEqual(len(game.deck), deck_before - 2)
        self.assertEqual(game.current_idx, 2)

    def test_wild_sets_chosen_color(self):
        game = make_game(2)
        player = game.players[0]
        player.hand = [uno.Card("Wild", "Wild"), uno.Card("Blue", "1")]
        game.play_card(player, 0, "Green")
        self.assertEqual(game.active_color, "Green")
        self.assertEqual(game.current_idx, 1)

    def test_wild_without_valid_color_falls_back_to_hand_color(self):
        game = make_game(2)
        player = game.players[0]
        player.hand = [uno.Card("Wild", "Wild"), uno.Card("Blue", "1"), uno.Card("Blue", "2")]
        game.play_card(player, 0, None)
        self.assertEqual(game.active_color, "Blue")

    def test_wild_draw_four_gives_four_cards(self):
        game = make_game(3)
        player = game.players[0]
        victim = game.players[1]
        victim.hand = []
        player.hand = [uno.Card("Wild", "Wild Draw Four"), uno.Card("Blue", "1")]
        game.play_card(player, 0, "Yellow")
        self.assertEqual(len(victim.hand), 4)
        self.assertEqual(game.active_color, "Yellow")

    def test_playing_last_card_wins(self):
        game = make_game(2)
        player = game.players[0]
        player.hand = [uno.Card("Red", "9")]
        ok, status = game.play_card(player, 0)
        self.assertTrue(ok)
        self.assertEqual(status, "win")
        self.assertTrue(game.game_over)
        self.assertIs(game.winner, player)

    def test_reshuffle_recycles_discard_except_top(self):
        game = make_game(2)
        game.deck = []
        game.discard = [uno.Card("Red", "1"), uno.Card("Red", "2"), uno.Card("Red", "3")]
        top_before = game.top_card()
        drawn = game.draw_card()
        self.assertEqual(game.discard, [top_before])
        self.assertEqual(len(game.deck), 1)
        self.assertIsNot(drawn, top_before)

    def test_force_draw(self):
        game = make_game(2)
        player = game.players[0]
        player.hand = []
        drawn = game.force_draw(player, 3)
        self.assertEqual(len(drawn), 3)
        self.assertEqual(player.hand, drawn)


class BotTests(unittest.TestCase):
    def test_bot_prefers_action_cards(self):
        bot = uno.Player("Bot")
        bot.hand = [uno.Card("Red", "9"), uno.Card("Red", "Skip"), uno.Card("Red", "Draw Two")]
        chosen = uno.bot_choose_card(bot, uno.Card("Red", "5"), "Red")
        self.assertEqual(chosen.value, "Draw Two")

    def test_bot_tie_breaks_towards_most_common_color(self):
        bot = uno.Player("Bot")
        bot.hand = [uno.Card("Red", "5"), uno.Card("Blue", "5"), uno.Card("Blue", "7")]
        chosen = uno.bot_choose_card(bot, uno.Card("Red", "5"), "Red")
        self.assertEqual((chosen.color, chosen.value), ("Blue", "5"))

    def test_bot_returns_none_without_playable_card(self):
        bot = uno.Player("Bot")
        bot.hand = [uno.Card("Green", "2")]
        self.assertIsNone(uno.bot_choose_card(bot, uno.Card("Red", "5"), "Red"))

    def test_bot_color_picks_majority(self):
        bot = uno.Player("Bot")
        bot.hand = [uno.Card("Green", "1"), uno.Card("Green", "2"), uno.Card("Red", "3")]
        self.assertEqual(uno.bot_choose_color(bot), "Green")

    def test_bot_color_with_only_wilds_returns_valid_color(self):
        bot = uno.Player("Bot")
        bot.hand = [uno.Card("Wild", "Wild")]
        self.assertIn(uno.bot_choose_color(bot), uno.COLORS)


class InteractionTests(unittest.TestCase):
    def test_ask_color_retries_until_valid(self):
        with patch("builtins.input", side_effect=["x", "9", "3"]):
            self.assertEqual(uno.ask_color(), "Blue")

    def test_human_turn_plays_selected_card(self):
        game = make_game(2)
        player = game.players[0]
        player.hand = [uno.Card("Red", "8"), uno.Card("Blue", "1")]
        with patch("builtins.input", return_value="0"):
            uno.human_turn(game, player)
        self.assertEqual([c.value for c in player.hand], ["1"])
        self.assertEqual(game.discard[-1].value, "8")

    def test_human_turn_draws_when_no_playable_card(self):
        game = make_game(2)
        player = game.players[0]
        player.hand = [uno.Card("Green", "2")]
        game.deck = [uno.Card("Blue", "1")]
        with patch("builtins.input", return_value="n"):
            uno.human_turn(game, player)
        self.assertEqual(len(player.hand), 2)
        self.assertEqual(game.current_idx, 1)


class FullGameTests(unittest.TestCase):
    def test_bot_only_game_finishes_with_a_winner(self):
        random.seed(42)
        game = uno.UnoGame(num_bots=2)
        for player in game.players:
            player.is_human = False
        game.deal()
        turns = 0
        while not game.game_over and turns < 3000:
            turns += 1
            player = game.players[game.current_idx]
            top = game.top_card()
            card = uno.bot_choose_card(player, top, game.active_color)
            if card is None:
                drawn = game.force_draw(player, 1)[0]
                if drawn.matches(top, game.active_color):
                    color = uno.bot_choose_color(player) if drawn.is_wild() else None
                    game.play_card(player, len(player.hand) - 1, color)
                else:
                    game.advance_turn()
            else:
                idx = player.hand.index(card)
                color = uno.bot_choose_color(player) if card.is_wild() else None
                game.play_card(player, idx, color)
        self.assertTrue(game.game_over, "bot-only game did not finish within 3000 turns")
        self.assertIsNotNone(game.winner)
        self.assertEqual(game.winner.hand, [])
        self.assertLess(turns, 3000)


if __name__ == "__main__":
    unittest.main()