"""Exercise round and leaderboard screens using Tk widgets and temporary scores."""

import tempfile
import unittest
from pathlib import Path
from string import ascii_lowercase
from unittest.mock import patch

from game import BASE_POINTS, HINT_COST, MAX_MISTAKES, MISTAKE_COST, load_scores, save_score
from words import CLUES

try:
    import tkinter as tk
    from tkinter import ttk
except ImportError:
    tk = None


def widgets_in(parent):
    for child in parent.winfo_children():
        yield child
        yield from widgets_in(child)


@unittest.skipIf(tk is None, "Tkinter is unavailable")
class ResultScreenTests(unittest.TestCase):
    def setUp(self):
        from main import App

        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Tk needs a desktop display: {error}")
        self.addCleanup(self.root.destroy)
        self.root.withdraw()
        self.app = App(self.root)
        self.assertFalse(self.app.score_saved)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "scores.json"
        writer = patch("main.save_score", side_effect=lambda row: save_score(row, self.path))
        self.save = writer.start()
        self.addCleanup(writer.stop)
        self.app.name.set("Sam")
        self.app.level.set("Medium")
        self.click("Start Game")

    def click(self, text):
        for widget in widgets_in(self.app.body):
            if isinstance(widget, ttk.Button) and widget["text"] == text:
                return widget.invoke()
        self.fail(f"Missing button: {text}")

    def guess(self, letter):
        self.app.letter.insert(0, letter)
        self.app.guess_button.invoke()

    def win(self):
        for letter in dict.fromkeys(self.app.game.word):
            self.guess(letter)

    def check_result(self, title, score, remaining):
        labels = [widget["text"] for widget in widgets_in(self.app.body)
                  if isinstance(widget, tk.Label)]
        for text in (title, self.app.game.word.upper(), "Final score", str(score),
                     "Attempts remaining", f"{remaining} / {MAX_MISTAKES}"):
            self.assertIn(text, labels)
        for widget in (self.app.letter, self.app.guess_button, self.app.hint_button):
            self.assertFalse(widget.winfo_exists())
        self.app.submit_guess()
        self.app.take_hint()
        self.app.store_result()
        self.assertEqual(self.save.call_count, 1)
        self.assertEqual(load_scores(self.path), [
            {"name": "Sam", "difficulty": "Medium", "score": score, "result": self.app.game.result}
        ])

    def test_win_then_play_again(self):
        word = self.app.game.word
        self.app.hint_button.invoke()
        self.guess(next(letter for letter in ascii_lowercase if letter not in word))
        self.win()
        score = BASE_POINTS["Medium"] - HINT_COST - MISTAKE_COST
        timer = self.app.confetti_timer
        self.assertIsNotNone(timer)
        self.check_result("🎉 Congratulations! You Won!", score, MAX_MISTAKES - 1)
        self.assertEqual(self.app.confetti_timer, timer)

        self.click("Play Again")
        self.assertNotIn(timer, self.root.tk.call("after", "info"))
        self.assertIsNone(self.app.confetti_timer)
        self.assertNotEqual(self.app.game.word, word)
        self.assertEqual(self.app.game.difficulty, "Medium")
        self.assertEqual(self.app.game.remaining(), MAX_MISTAKES)
        self.win()
        self.assertEqual(len(load_scores(self.path)), 2)
        self.click("Main Menu")

    def test_hint_count_refreshes_after_guess(self):
        with patch("game.random.choice", return_value=("pepper", "Food")):
            self.click("Restart")
        self.assertEqual(self.app.hint_note["text"], "")
        self.app.hint_button.invoke()
        count = self.app.game.matching_count()
        self.assertGreater(count, 1)
        self.assertIn(f"\n{count} dictionary words", self.app.hint_note["text"])
        self.guess("p")
        self.assertIn("\n1 dictionary word matches", self.app.hint_note["text"])
        self.assertNotIn("pepper", self.app.hint_note["text"])
        self.assertEqual(self.app.points["text"], "Score: 80")

    def test_leaderboard_filters_and_empty_state(self):
        rows = [{"name": "Sam", "difficulty": "Easy", "score": 60, "result": "Win"},
                {"name": "Ali", "difficulty": "Hard", "score": 96, "result": "Win"},
                {"name": "Tom", "difficulty": "Easy", "score": 0, "result": "Loss"}]
        self.click("Main Menu")
        with patch("main.load_scores", return_value=rows):
            self.click("Leaderboard")
        widgets = list(widgets_in(self.app.body))
        table = next(w for w in widgets if isinstance(w, ttk.Treeview))
        toggle = next(w for w in widgets if isinstance(w, ttk.Checkbutton))

        def players():
            return [table.set(item, "Player") for item in table.get_children()]

        self.assertEqual(players(), ["Ali", "Sam"])
        self.click("Easy")
        self.assertEqual(players(), ["Sam"])
        toggle.invoke()
        self.assertEqual(players(), ["Sam", "Tom"])
        self.click("Medium")
        self.assertEqual(players(), [])
        self.assertTrue(any(isinstance(w, tk.Label) and "No scores" in w["text"]
                            and w.winfo_manager() == "pack" for w in widgets))
        self.click("Hard")
        self.assertEqual(players(), ["Ali"])
        self.click("All")
        self.assertEqual(players(), ["Ali", "Sam", "Tom"])

    def test_loss_then_main_menu(self):
        misses = [letter for letter in ascii_lowercase if letter not in self.app.game.word]
        for letter in misses[:MAX_MISTAKES]:
            self.guess(letter)
        self.check_result("Game Over", 0, 0)
        self.assertIsNone(self.app.confetti_timer)
        self.click("Main Menu")
        self.assertTrue(self.app.name_entry.winfo_exists())
        self.click("Start Game")
        self.assertEqual(self.app.game.result, "Playing")
        self.assertEqual(self.app.game.remaining(), MAX_MISTAKES)
        self.assertEqual(len(load_scores(self.path)), 1)

    def test_easy_clues_then_solve_from_entry(self):
        self.click("Main Menu")
        self.app.level.set("Easy")
        with patch("game.random.choice", return_value=("grape", "Food")):
            self.click("Start Game")
        first = self.app.clue_note["text"]
        self.assertEqual(first, "Bu meva tokda bosh-bosh bo‘lib o‘sadi.")
        self.guess("apple")
        self.assertEqual(self.app.clue_note["text"], first)
        self.guess("x")
        self.assertIn("mayiz", self.app.clue_note["text"])
        self.guess("GRAPE")
        self.assertEqual(load_scores(self.path), [
            {"name": "Sam", "difficulty": "Easy", "score": 44, "result": "Win"}
        ])

    def test_medium_and_hard_clues_stay_visible(self):
        for level in ("Medium", "Hard"):
            self.app.level.set(level)
            self.click("Restart")
            word = self.app.game.word
            self.assertEqual(self.app.clue_note["text"], CLUES[word][0])
            self.assertEqual(self.app.clue_note.winfo_manager(), "pack")
            for letter in [c for c in ascii_lowercase if c not in word][:2]:
                self.guess(letter)
            self.assertEqual(self.app.clue_note["text"], CLUES[word][0])

    def test_retry_saves_once_without_restarting_confetti(self):
        lock = self.path.with_suffix(".json.tmp")
        lock.touch()
        self.win()
        timer = self.app.confetti_timer
        self.assertIn("Could not save", self.app.save_status["text"])
        self.assertEqual(load_scores(self.path), [])
        lock.unlink()
        self.click("Retry save")
        self.app.store_result()
        self.assertEqual(self.save.call_count, 2)  # One failed write, one successful retry.
        self.assertEqual(len(load_scores(self.path)), 1)
        self.assertEqual(self.app.confetti_timer, timer)
        self.click("Main Menu")
        self.assertNotIn(timer, self.root.tk.call("after", "info"))


if __name__ == "__main__":
    unittest.main()
