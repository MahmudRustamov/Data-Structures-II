import os
import tempfile
import time
import unittest
from pathlib import Path
from string import ascii_lowercase
from unittest.mock import patch

import benchmark
from algorithms import HashTable, Trie, dfs_words, linear_search, merge_sort
from game import (BASE_POINTS, HINT_COST, MAX_MISTAKES, MISTAKE_COST, WordGame,
                  build_trie, difficulty_for, leaderboard_rows, load_scores, new_game, save_score)
from words import CLUES, WORDS


class TrieTests(unittest.TestCase):
    def setUp(self):
        self.trie = Trie()
        for word in ["map", "maple", "mango", "moth", "map"]:
            self.trie.insert(word)

    def test_exact_word_and_prefix(self):
        self.assertTrue(self.trie.search("map"))
        self.assertTrue(self.trie.starts_with("ma"))
        self.assertFalse(self.trie.search("ma"))
        self.assertFalse(self.trie.starts_with("mat"))

    def test_dfs_collects_complete_words_once(self):
        self.assertCountEqual(self.trie.get_words_with_prefix("ma"),
                              ["map", "maple", "mango"])
        self.assertEqual(self.trie.get_words_with_prefix("maple"), ["maple"])
        self.assertEqual(self.trie.get_words_with_prefix("z"), [])

    def test_empty_prefix_and_empty_dictionary(self):
        self.assertEqual(Trie().get_words_with_prefix(""), [])
        self.assertCountEqual(self.trie.get_words_with_prefix(""),
                              ["map", "maple", "mango", "moth"])

    def test_prefix_limits(self):
        expected = ["map", "maple", "mango"]
        for limit in (0, 1, 2, 8, None):
            with self.subTest(limit=limit):
                self.assertEqual(self.trie.get_words_with_prefix("ma", limit), expected[:limit])

    def test_prefix_stops_before_visiting_more_nodes(self):
        with patch("algorithms.dfs_words", wraps=dfs_words) as visit:
            self.assertEqual(self.trie.get_words_with_prefix("ma", limit=1), ["map"])
            self.assertEqual(visit.call_count, 2)  # ma and map

    def test_pattern_requires_a_complete_word_of_the_right_length(self):
        self.assertEqual(self.trie.get_words_matching("___"), ["map"])
        self.assertCountEqual(self.trie.get_words_matching("_____"), ["maple", "mango"])
        for pattern in ("", "ma", "ma__e_", "x___", "_a_a_"):
            with self.subTest(pattern=pattern):
                self.assertEqual(self.trie.get_words_matching(pattern), [])

    def test_pattern_prunes_known_and_banned_letters(self):
        self.assertEqual(self.trie.get_words_matching("m_p_e"), ["maple"])
        self.assertEqual(self.trie.get_words_matching("m____", banned="p"), ["mango"])
        self.assertEqual(self.trie.get_words_matching("m_p__", banned=["p"]), ["maple"])
        self.assertEqual(self.trie.get_words_matching("_____", banned="an"), [])

    def test_pattern_never_descends_into_excluded_branches(self):
        # These branches cannot match. Accessing either sentinel would fail.
        self.trie.root.children["z"] = None
        self.trie.root.children["m"].children["o"] = None
        self.assertEqual(self.trie.get_words_matching("m__", banned="o"), ["map"])


class HashTableTests(unittest.TestCase):
    def test_collisions_and_duplicate_keys(self):
        table = HashTable(1, resize=False)  # Every key must share a bucket.
        self.assertTrue(table.insert("a"))
        self.assertTrue(table.insert("n"))
        self.assertTrue(table.contains("a"))
        self.assertTrue(table.contains("n"))
        self.assertFalse(table.contains("z"))
        self.assertFalse(table.insert("a"))
        self.assertEqual(table.buckets[0], ["a", "n"])
        self.assertEqual(table.size, 2)

    def test_bucket_is_computed_once_for_normal_operations(self):
        table = HashTable()
        with patch.object(table, "_bucket", wraps=table._bucket) as bucket:
            table.insert("cat")
            table.insert("cat")
            table.contains("cat")
            self.assertEqual(bucket.call_count, 3)

    def test_resize_only_above_threshold_and_clear_keeps_capacity(self):
        table = HashTable(4)
        for key in ("a", "e", "i"):
            table.insert(key)
        self.assertFalse(table.insert("e"))
        self.assertEqual(table.size, 3)
        self.assertEqual(len(table.buckets), 4)
        table.insert("m")
        self.assertEqual(len(table.buckets), 8)
        self.assertEqual(table.size, 4)
        for key in ("a", "e", "i", "m"):
            self.assertTrue(table.contains(key))
            self.assertFalse(table.insert(key))
        table.clear()
        self.assertEqual(table.size, 0)
        self.assertEqual(len(table.buckets), 8)
        self.assertFalse(table.contains("m"))
        self.assertTrue(table.insert("m"))
        self.assertEqual(table.size, 1)

    def test_one_bucket_grows_and_preserves_every_key(self):
        table = HashTable(1)
        for letter in ascii_lowercase:
            self.assertTrue(table.insert(letter))
            self.assertLessEqual(table.size / len(table.buckets), 0.75)
        self.assertEqual(table.size, 26)
        for letter in ascii_lowercase:
            self.assertTrue(table.contains(letter))

    def test_clear_all_chains(self):
        table = HashTable()
        table.insert("cat")
        table.insert("dog")
        table.clear()
        self.assertFalse(table.contains("cat"))
        self.assertFalse(table.contains("dog"))
        self.assertTrue(table.insert("cat"))


class SearchAndSortTests(unittest.TestCase):
    def test_linear_search_all_positions(self):
        self.assertEqual(linear_search("pepper", "p"), [0, 2, 3])
        self.assertEqual(linear_search("pepper", "x"), [])
        self.assertEqual(linear_search("", "a"), [])

    def test_merge_sort_descending_and_stable(self):
        rows = [{"name": "A", "score": 3}, {"name": "B", "score": 9},
                {"name": "C", "score": 3}, {"name": "D", "score": 5}]
        self.assertEqual([r["name"] for r in merge_sort(rows)], ["B", "D", "A", "C"])
        self.assertEqual(rows[0]["name"], "A")

    def test_merge_sort_small_inputs(self):
        self.assertEqual(merge_sort([]), [])
        self.assertEqual(merge_sort([{"score": 1}]), [{"score": 1}])

    def test_custom_key_keeps_ties_in_input_order(self):
        names = ["Ali", "Alisher", "Sam", "Zo", "Max"]
        self.assertEqual(merge_sort(names, key=len), ["Alisher", "Ali", "Sam", "Max", "Zo"])

    def test_filter_before_top_ten_and_keep_ties(self):
        rows = [{"name": str(i), "difficulty": "Hard", "score": 100 + i, "result": "Win"}
                for i in range(12)]
        easy = [{"name": name, "difficulty": "Easy", "score": 44, "result": "Win"}
                for name in ("Sam", "Ali")]
        loss = {"name": "Leo", "difficulty": "Easy", "score": 0, "result": "Loss"}
        rows.extend(easy + [loss])
        self.assertEqual(leaderboard_rows(rows), rows[11:1:-1])
        self.assertEqual(leaderboard_rows(rows, "Easy"), easy)
        self.assertEqual(leaderboard_rows(rows, "Easy", hide_losses=False), easy + [loss])
        self.assertEqual(leaderboard_rows(rows, "Medium"), [])
        self.assertEqual(leaderboard_rows([loss]), [])


class RoundTests(unittest.TestCase):
    def setUp(self):
        self.trie = build_trie()
        self.game = WordGame("pepper", "Food", self.trie)

    def test_correct_guess_reveals_all_copies(self):
        self.assertEqual(self.game.guess(" P "), "correct")
        self.assertEqual("".join(self.game.revealed), "p_pp__")
        self.assertEqual(self.game.remaining(), MAX_MISTAKES)

    def test_mistakes_and_duplicates(self):
        self.assertEqual(self.game.guess("x"), "incorrect")
        self.assertEqual(self.game.guess("X"), "duplicate")
        self.game.guess("p")
        self.assertEqual(self.game.guess("P"), "duplicate")
        self.assertEqual(self.game.misses, ["x"])
        self.assertEqual(self.game.remaining(), MAX_MISTAKES - 1)
        self.assertEqual(self.game.score(), BASE_POINTS["Medium"] - MISTAKE_COST)

    def test_invalid_guesses_leave_round_unchanged(self):
        for text in ["", "   ", "ab", "5", "!", "é", "🙂", "K"]:
            with self.subTest(text=text):
                self.assertEqual(self.game.guess(text), "invalid")
        self.assertEqual(self.game.remaining(), MAX_MISTAKES)
        self.assertEqual(self.game.score(), BASE_POINTS["Medium"])
        self.assertEqual("".join(self.game.revealed), "______")

    def test_hint_uses_prefix_examples_and_costs_once(self):
        trie = Trie()
        for word in ["pepper", "piano", "paper", "apple"]:
            trie.insert(word)
        game = WordGame("pepper", "Food", trie)
        hint = game.use_hint()
        self.assertIn("First letter: P", hint)
        self.assertIn("piano", hint)
        self.assertIn("paper", hint)
        self.assertNotIn("pepper", hint)
        self.assertNotIn("apple", hint)
        self.assertEqual(game.use_hint(), hint)
        self.assertEqual(game.score(), BASE_POINTS["Medium"] - HINT_COST)
        self.assertEqual(game.revealed, ["_"] * 6)
        self.assertEqual(game.guess("p"), "correct")

    def test_hint_limits_prefix_lookup_even_if_answer_is_late(self):
        trie = Trie()
        for word in ("panda", "paper", "peach", "pepper", "piano"):
            trie.insert(word)
        game = WordGame("piano", "Music", trie)
        with patch.object(trie, "get_words_with_prefix", wraps=trie.get_words_with_prefix) as lookup:
            hint = game.use_hint()
            lookup.assert_called_once_with("p", limit=4)
        self.assertIn("panda, paper, peach", hint)
        self.assertNotIn("pepper", hint)
        self.assertNotIn("piano", hint)

    def test_live_count_uses_board_and_only_single_letter_misses(self):
        trie = Trie()
        for word in ("pepper", "popper", "banana", "peach"):
            trie.insert(word)
        game = WordGame("pepper", "Food", trie)
        self.assertEqual(game.hint_text, "")
        self.assertIn("\n3 dictionary words match the current board.", game.use_hint())
        game.guess("banana")
        self.assertEqual(game.matching_count(), 3)
        game.guess("p")
        self.assertIn("\n2 dictionary words match", game.hint_text)
        game.guess("o")
        self.assertIn("\n1 dictionary word matches", game.hint_text)
        self.assertNotIn("pepper", game.hint_text)
        self.assertEqual(game.use_hint(), game.hint_text)
        self.assertEqual(game.score(), BASE_POINTS["Medium"] - HINT_COST - 2 * MISTAKE_COST)

    def test_clue_coverage_and_second_clue_after_two_distinct_misses(self):
        for category, words in WORDS.items():
            for word in words:
                with self.subTest(word=word):
                    game = WordGame(word, category, self.trie)
                    clues = CLUES[word]
                    self.assertIsInstance(clues, tuple)
                    self.assertEqual(len(clues), 2 if game.difficulty == "Easy" else 1)
                    for clue in clues:
                        self.assertTrue(clue.strip())
                        self.assertNotIn(word, clue.lower())
                    first, = game.visible_clues()
                    self.assertEqual(first, clues[0])
                    self.assertEqual(game.score(), BASE_POINTS[game.difficulty])
                    game.guess(word[0])
                    game.guess("!")
                    misses = [c for c in ascii_lowercase if c not in word]
                    game.guess(misses[0])
                    game.guess(misses[0].upper())
                    self.assertEqual(game.visible_clues(), (first,))
                    game.guess(misses[1])
                    self.assertEqual(game.visible_clues(), clues)
                    if game.difficulty == "Easy":
                        self.assertNotEqual(clues[1], first)
                    self.assertEqual(game.score(), BASE_POINTS[game.difficulty] - 2 * MISTAKE_COST)

    def test_whole_word_miss_repeat_and_solve(self):
        self.game.guess("p")
        self.assertEqual(self.game.guess("banana"), "incorrect")
        self.assertEqual(self.game.guess("BANANA"), "duplicate")
        self.assertEqual(self.game.misses, ["banana"])
        self.assertEqual("".join(self.game.revealed), "p_pp__")
        self.assertEqual(self.game.guess(" PePPer "), "correct")
        self.assertEqual(self.game.result, "Win")
        self.assertEqual("".join(self.game.revealed), "pepper")
        self.assertEqual(self.game.remaining(), MAX_MISTAKES - 1)
        self.assertEqual(self.game.guess("pepper"), "finished")

    def test_win_and_final_score(self):
        self.game.use_hint()
        self.game.guess("x")
        for letter in "per":
            self.game.guess(letter)
        self.assertEqual(self.game.result, "Win")
        self.assertEqual(self.game.score(), 72)
        self.assertEqual(self.game.guess("y"), "finished")
        self.assertEqual(self.game.remaining(), 5)

    def test_loss_ends_round(self):
        for letter in "abcdfg":
            self.game.guess(letter)
        self.assertEqual(self.game.result, "Loss")
        self.assertEqual(self.game.remaining(), 0)
        self.assertEqual(self.game.score(), 0)
        self.assertEqual(self.game.guess("p"), "finished")
        self.assertEqual(self.game.use_hint(), "")

    def test_difficulty_boundaries_and_restart(self):
        for word, level in [("pear", "Easy"), ("apple", "Easy"), ("pepper", "Medium"),
                            ("elephant", "Medium"), ("pineapple", "Hard")]:
            self.assertEqual(difficulty_for(word), level)
        for level in BASE_POINTS:
            game = new_game(level, self.trie)
            self.assertEqual(game.difficulty, level)
            self.assertEqual(game.score(), BASE_POINTS[level])
            self.assertIn(game.word, WORDS[game.category])
            again = new_game(level, self.trie, game.word)
            self.assertNotEqual(again.word, game.word)
            self.assertEqual(again.result, "Playing")
            self.assertEqual(again.remaining(), MAX_MISTAKES)

    def test_every_word_is_playable_and_has_a_hint_neighbor(self):
        seen = []
        for category, words in WORDS.items():
            for word in words:
                self.assertTrue(word.isascii() and word.isalpha() and word.islower())
                self.assertNotIn(word, seen)
                self.assertTrue(self.trie.search(word))
                self.assertGreater(len(self.trie.get_words_with_prefix(word[0])), 1)
                hint = WordGame(word, category, self.trie).use_hint()
                self.assertNotIn(word, hint.lower().splitlines()[0])
                seen.append(word)


class BenchmarkTests(unittest.TestCase):
    def test_sorted_prefix_matches_scan_at_boundaries(self):
        words = ["am", "amber", "ant", "apt", "zoo"]
        for prefix in ("", "a", "am", "an", "b", "zoo", "zz"):
            self.assertEqual(benchmark.sorted_prefix(words, prefix),
                             benchmark.list_prefix(words, prefix))

    def test_crowded_table_and_all_lookup_methods(self):
        words = benchmark.make_words(100)
        crowded = benchmark.build_table(words, crowded=True)
        self.assertEqual(len(crowded.buckets), 10)
        self.assertEqual(crowded.size, len(words))
        for word in words:
            self.assertTrue(crowded.contains(word))
        self.assertFalse(crowded.contains("zzzz"))
        self.assertEqual(len(benchmark.lookup_times(words)), 7)

    def test_bad_results_stop_before_timing(self):
        words = benchmark.make_words(100)
        with patch("benchmark.average_us") as timer:
            with patch("benchmark.sorted_prefix", return_value=[]):
                with self.assertRaisesRegex(AssertionError, "Prefix"):
                    benchmark.lookup_times(words)
            with patch("benchmark.HashTable.contains", return_value=False):
                with self.assertRaisesRegex(AssertionError, "Exact"):
                    benchmark.lookup_times(words)
            timer.assert_not_called()

    def test_build_measurements_for_all_indexes(self):
        words = benchmark.make_words(100)
        for builder in (benchmark.build_trie, benchmark.build_table, sorted, set):
            with self.subTest(builder=builder):
                milliseconds, peak = benchmark.measure_build(builder, words)
                self.assertGreaterEqual(milliseconds, 0)
                self.assertGreater(peak, 0)


class StorageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "scores.json"
        self.row = {"name": "Ali", "score": 52, "difficulty": "Easy", "result": "Win"}

    def test_missing_file_and_saved_rounds(self):
        self.assertEqual(load_scores(self.path), [])
        save_score(self.row, self.path)
        second = dict(self.row, name="Zoë", score=60)
        save_score(second, self.path)
        self.assertEqual(load_scores(self.path), [self.row, second])

    def test_damaged_scores_are_preserved(self):
        for invalid in ["", "{", "{}", "[null]", '[{"score": "ten"}]']:
            with self.subTest(invalid=invalid):
                self.path.write_text(invalid, encoding="utf-8")
                with self.assertRaises(ValueError):
                    save_score(self.row, self.path)
                self.assertEqual(self.path.read_text(encoding="utf-8"), invalid)
                self.assertFalse(self.path.with_name("scores.json.tmp").exists())

    def test_busy_file_can_be_retried(self):
        pending = self.path.with_name("scores.json.tmp")
        pending.write_text("busy", encoding="utf-8")
        now = int(time.time())
        for age in (60, 1800):
            os.utime(pending, (now - age, now - age))
            with patch("game.time.time", return_value=now):
                with self.assertRaisesRegex(OSError, "Save in progress"):
                    save_score(self.row, self.path)
        self.assertEqual(pending.read_text(encoding="utf-8"), "busy")
        pending.unlink()
        save_score(self.row, self.path)
        self.assertEqual(load_scores(self.path), [self.row])

    def test_stale_file_is_removed_before_appending_to_saved_scores(self):
        save_score(self.row, self.path)
        pending = self.path.with_suffix(".json.tmp")
        pending.write_text("partial write", encoding="utf-8")
        old = time.time() - 1801
        os.utime(pending, (old, old))
        new = dict(self.row, name="Sam")
        save_score(new, self.path)
        self.assertEqual(load_scores(self.path), [self.row, new])
        self.assertFalse(pending.exists())

    @unittest.skipUnless(os.name == "posix", "POSIX file locking")
    def test_stale_cleanup_spares_a_replacement_writer(self):
        pending = self.path.with_suffix(".json.tmp")
        pending.touch()
        old = time.time() - 3600
        os.utime(pending, (old, old))

        def replace_pending(file, operation):
            pending.unlink()
            pending.write_text("fresh", encoding="utf-8")

        with patch("game.fcntl.flock", side_effect=replace_pending):
            with self.assertRaisesRegex(OSError, "Save in progress"):
                save_score(self.row, self.path)
        self.assertEqual(pending.read_text(encoding="utf-8"), "fresh")


if __name__ == "__main__":
    unittest.main()
