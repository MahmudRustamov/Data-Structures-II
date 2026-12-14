"""Tkinter screens for the Smart Word Guessing Game."""

import random
import tkinter as tk
from tkinter import font, ttk

from game import (BASE_POINTS, HINT_COST, MAX_MISTAKES, MISTAKE_COST, build_trie,
                  leaderboard_rows, load_scores, new_game, save_score)


PAPER = "#f3f4ee"
CARD = "#ffffff"
INK = "#18362e"
MUTED = "#50665c"
GREEN = "#21634d"
PALE = "#e6f0e7"
BORDER = "#cdd8cd"
RUST = "#983e28"
LENGTHS = {"Easy": "4–5 letters", "Medium": "6–8 letters", "Hard": "9+ letters"}


class App:
    def __init__(self, root):
        self.root = root
        root.title("Smart Word Guessing Game")
        root.geometry("760x620")
        root.minsize(660, 590)
        root.configure(bg=PAPER)
        self.family = font.nametofont("TkDefaultFont").actual("family")
        self.mono = font.nametofont("TkFixedFont").actual("family")
        self.trie = build_trie()
        self.name = tk.StringVar()
        self.level = tk.StringVar(value="Easy")
        self.game = None
        self.score_saved = False
        self.confetti_timer = None
        self.setup_styles()

        header = tk.Frame(root, bg=INK, padx=26, pady=14)
        header.pack(fill="x")
        # A small branching tree echoes the dictionary Trie.
        mark = tk.Canvas(header, width=32, height=28, bg=INK, highlightthickness=0)
        mark.pack(side="left", padx=(0, 12))
        mark.create_line(16, 6, 6, 22, fill="#b3d7ab", width=2)
        mark.create_line(16, 6, 26, 22, fill="#b3d7ab", width=2)
        for x, y in [(16, 6), (6, 22), (26, 22)]:
            mark.create_oval(x-4, y-4, x+4, y+4, fill="#d5ecc6", outline=INK)
        self.label(header, "Smart Word Guessing Game", 16, CARD, True).pack(side="left")
        self.label(header, "Data Structures II", 11, "#d5ecc6").pack(side="right")
        self.body = tk.Frame(root, bg=PAPER, padx=30, pady=20)
        self.body.pack(fill="both", expand=True)
        self.show_menu()

    def setup_styles(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TButton", font=(self.family, 12), padding=(14, 8),
                        background=CARD, foreground=INK, bordercolor=BORDER)
        style.map("TButton", background=[("disabled", PAPER), ("active", PALE)],
                  foreground=[("disabled", MUTED)])
        style.configure("Primary.TButton", background=GREEN, foreground=CARD,
                        bordercolor=GREEN, font=(self.family, 12, "bold"))
        style.map("Primary.TButton", background=[("disabled", BORDER), ("active", INK)],
                  foreground=[("disabled", MUTED), ("active", CARD)])
        style.configure("TRadiobutton", background=CARD, foreground=INK,
                        font=(self.family, 12), padding=(0, 5))
        style.map("TRadiobutton", background=[("active", PALE)])
        style.configure("TCheckbutton", background=CARD, foreground=INK, font=(self.family, 12))
        style.map("TCheckbutton", background=[("active", PALE)])
        style.configure("TEntry", fieldbackground=CARD, foreground=INK, padding=6)
        style.configure("Horizontal.TProgressbar", background=GREEN,
                        troughcolor=PALE, bordercolor=BORDER)
        style.configure("Treeview", rowheight=26, background=CARD, foreground=INK,
                        fieldbackground=CARD, font=(self.family, 12))
        style.configure("Treeview.Heading", background=PALE, foreground=INK,
                        font=(self.family, 11, "bold"))

    def label(self, parent, text, size=12, color=INK, bold=False, **options):
        return tk.Label(parent, text=text, bg=parent["bg"], fg=color, anchor="w",
                        justify="left", font=(self.family, size, "bold" if bold else "normal"),
                        **options)

    def clear_screen(self):
        if self.confetti_timer is not None:
            self.root.after_cancel(self.confetti_timer)
            self.confetti_timer = None
        for widget in self.body.winfo_children():
            widget.destroy()

    def heading(self, title, subtitle=None):
        self.label(self.body, title, 26, bold=True).pack(anchor="w")
        if subtitle:
            self.label(self.body, subtitle, 13, MUTED).pack(anchor="w", pady=(2, 0))

    def card(self):
        box = tk.Frame(self.body, bg=CARD, padx=20, pady=16,
                       highlightthickness=1, highlightbackground=BORDER)
        box.pack(fill="x", pady=(14, 0))
        return box

    def show_menu(self):
        self.clear_screen()
        self.heading("Start a game", "Find the hidden word before your sixth mistake.")
        settings = self.card()
        self.label(settings, "Player name", 13, bold=True).pack(anchor="w")
        self.name_entry = ttk.Entry(settings, textvariable=self.name, font=(self.family, 14))
        self.name_entry.pack(fill="x", pady=(4, 0))
        self.name_entry.bind("<Return>", lambda event: self.start_game())
        self.name_entry.focus_set()
        self.name_message = self.label(settings, "Enter 1–20 characters.", 11, MUTED)
        self.name_message.pack(anchor="w", pady=(3, 12))
        self.label(settings, "Difficulty", 13, bold=True).pack(anchor="w")
        levels = tk.Frame(settings, bg=CARD)
        levels.pack(fill="x", pady=(2, 14))
        for column, level in enumerate(BASE_POINTS):
            levels.columnconfigure(column, weight=1, uniform="level")
            ttk.Radiobutton(levels, text=level, value=level, variable=self.level).grid(
                row=0, column=column, sticky="w")
            self.label(levels, LENGTHS[level], 11, MUTED).grid(
                row=1, column=column, sticky="w", padx=4)
        ttk.Button(settings, text="Start Game", style="Primary.TButton",
                   command=self.start_game).pack(anchor="w")

        nav = tk.Frame(self.body, bg=PAPER)
        nav.pack(fill="x", pady=18)
        ttk.Button(nav, text="Leaderboard", command=self.show_leaderboard).pack(side="left")
        ttk.Button(nav, text="How to Play", command=self.show_help).pack(side="left", padx=8)
        ttk.Button(nav, text="Exit", command=self.root.destroy).pack(side="right")

    def start_game(self):
        player = self.name.get().strip()
        if not 1 <= len(player) <= 20:
            self.name_message.config(text="Please enter a name with 1–20 characters.", fg=RUST)
            self.name_entry.focus_set()
            return
        self.name.set(player)
        previous_word = self.game.word if self.game else None
        self.game = new_game(self.level.get(), self.trie, previous_word)
        self.score_saved = False
        self.show_round()

    def show_round(self):
        self.clear_screen()
        game = self.game
        self.heading("Guess the word", f"{self.name.get()}   ·   {game.difficulty}   ·   {len(game.word)} letters")
        board = self.card()
        top = tk.Frame(board, bg=CARD)
        top.pack(fill="x")
        self.label(top, "Category: " + game.category, 13, bold=True).pack(side="left")
        self.points = self.label(top, "", 13, GREEN, True)
        self.points.pack(side="right")
        self.mask = tk.Label(board, bg=CARD, fg=INK, font=(self.mono, 24, "bold"))
        self.mask.pack(pady=(12, 8))
        self.clue_note = self.label(board, "", 13, GREEN, wraplength=540)
        self.clue_note.pack(anchor="w", pady=(0, 8))
        self.attempts = self.label(board, "", 12, bold=True)
        self.attempts.pack(anchor="w")
        self.progress = ttk.Progressbar(board, maximum=MAX_MISTAKES)
        self.progress.pack(fill="x", pady=4)
        self.wrong_guesses = self.label(board, "", 12, MUTED, wraplength=540)
        self.wrong_guesses.pack(anchor="w")

        self.label(self.body, "Your letter or word", 12, bold=True).pack(anchor="w", pady=(14, 3))
        controls = tk.Frame(self.body, bg=PAPER)
        controls.pack(fill="x")
        self.letter = ttk.Entry(controls, width=14, font=(self.mono, 15))
        self.letter.pack(side="left")
        self.letter.bind("<Return>", lambda event: self.submit_guess())
        self.guess_button = ttk.Button(controls, text="Guess", style="Primary.TButton",
                                       command=self.submit_guess)
        self.guess_button.pack(side="left", padx=8)
        self.hint_button = ttk.Button(controls, text=f"First-letter hint (−{HINT_COST})",
                                      command=self.take_hint)
        self.hint_button.pack(side="right")
        self.feedback = self.label(self.body, "Press Enter to guess.", 13)
        self.feedback.pack(anchor="w", pady=(8, 0))
        self.hint_note = self.label(self.body, "", 12, GREEN, wraplength=565)
        self.hint_note.pack(anchor="w", pady=2)

        footer = tk.Frame(self.body, bg=PAPER)
        footer.pack(side="bottom", fill="x")
        ttk.Button(footer, text="Main Menu", command=self.show_menu).pack(side="left")
        ttk.Button(footer, text="Restart", command=self.start_game).pack(side="left", padx=8)
        self.update_board()
        self.letter.focus_set()

    def update_board(self):
        game = self.game
        self.mask.config(text=" ".join(game.revealed).upper())
        self.clue_note.config(text="\n".join(game.visible_clues()))
        self.points.config(text=f"Score: {game.score()}")
        self.attempts.config(text=f"Attempts left: {game.remaining()} / {MAX_MISTAKES}")
        self.progress.configure(value=game.remaining())
        misses = ", ".join(game.misses).upper()
        self.wrong_guesses.config(text="Missed guesses: " + (misses or "None"))
        self.hint_note.config(text=game.hint_text)

    def submit_guess(self):
        # The last guess replaces the entry with the result screen.
        if self.game.result != "Playing":
            return
        outcome = self.game.guess(self.letter.get())
        if self.game.result != "Playing":
            self.show_result()
            return
        messages = {
            "correct": ("Correct! Keep going.", GREEN),
            "incorrect": ("Try a different letter or word.", RUST),
            "duplicate": ("You already tried that guess.", MUTED),
            "invalid": (f"Use A–Z to enter one letter or a {len(self.game.word)}-letter word.", RUST),
        }
        message, color = messages[outcome]
        self.letter.delete(0, "end")
        self.letter.focus_set()
        self.update_board()
        self.feedback.config(text=message, fg=color)

    def take_hint(self):
        if self.game.result != "Playing":
            return
        self.hint_note.config(text=self.game.use_hint())
        self.points.config(text=f"Score: {self.game.score()}")
        self.hint_button.state(["disabled"])
        self.letter.focus_set()

    def show_result(self):
        self.clear_screen()
        game = self.game
        won = game.result == "Win"
        self.heading("🎉 Congratulations! You Won!" if won else "Game Over")

        panel = tk.Frame(self.body, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        panel.pack(fill="x", pady=(18, 0))
        color = "#174d41" if won else "#673e37"
        banner = tk.Frame(panel, bg=color, padx=22, pady=18)
        banner.pack(fill="x")
        art = tk.Canvas(banner, width=144, height=112, bg=color, highlightthickness=0)
        art.pack(side="right")
        caption = "#c9e7d6" if won else "#f6d9ca"
        self.label(banner, "Correct word", 13, caption).pack(anchor="w")
        self.label(banner, game.word.upper(), 30, CARD, True).pack(anchor="w", pady=(4, 6))
        self.label(banner, f"{game.category}  ·  {game.difficulty}", 12, caption).pack(anchor="w")
        if won:
            # Cup handles, bowl, stem and base.
            for x in (41, 80):
                art.create_oval(x, 30, x + 23, 54, outline="#edbf62", width=4)
            art.create_polygon(49, 25, 95, 25, 91, 53, 81, 65, 72, 68, 63, 65, 53, 53,
                               fill="#ffdc86")
            art.create_line(72, 67, 72, 82, fill="#ffdc86", width=5)
            art.create_line(57, 84, 87, 84, fill="#edbf62", width=5, capstyle="round")
            self.start_confetti(art)
        else:
            # A magnifying glass beside the revealed answer.
            art.create_line(82, 64, 102, 84, fill=caption, width=7, capstyle="round")
            art.create_oval(44, 26, 89, 71, outline=caption, width=5)

        stats = tk.Frame(panel, bg=CARD, padx=22, pady=16)
        stats.pack(fill="x")
        stats.columnconfigure((0, 2), weight=1, uniform="stat")
        tk.Frame(stats, bg=BORDER, width=1).grid(row=0, column=1, rowspan=2, sticky="ns", padx=18)
        values = [(0, "Final score", game.score()),
                  (2, "Attempts remaining", f"{game.remaining()} / {MAX_MISTAKES}")]
        for column, label, value in values:
            self.label(stats, label, 12, MUTED).grid(row=0, column=column, sticky="w")
            self.label(stats, str(value), 22, bold=True).grid(row=1, column=column, sticky="w")

        actions = tk.Frame(self.body, bg=PAPER)
        actions.pack(fill="x", pady=(18, 0))
        ttk.Button(actions, text="Play Again", style="Primary.TButton",
                   command=self.start_game).pack(side="left")
        ttk.Button(actions, text="Main Menu", command=self.show_menu).pack(side="left", padx=8)
        self.save_button = ttk.Button(actions, text="Retry save", command=self.store_result)
        self.save_status = self.label(self.body, "", 12, MUTED, wraplength=540)
        self.save_status.pack(anchor="w", pady=(10, 0))
        self.store_result()

    def start_confetti(self, canvas):
        colors = ("#ffdc86", "#8fdbc3", "#f7a69a", "#c3c0ff")
        width, height = int(canvas["width"]), int(canvas["height"])
        for _ in range(38):
            x = random.randrange(width)
            y = random.randrange(-170, 90)
            canvas.create_line(x, y, x + random.choice((-3, 3)), y + 5,
                               fill=random.choice(colors), width=3, tags="confetti")
        canvas.tag_lower("confetti")

        def fall():
            canvas.move("confetti", 0, 3)
            top_of_confetti = canvas.bbox("confetti")[1]
            if top_of_confetti < height:
                self.confetti_timer = self.root.after(30, fall)
            else:
                canvas.delete("confetti")
                self.confetti_timer = None

        fall()

    def store_result(self):
        if self.score_saved or self.game.result == "Playing":
            return
        record = {"name": self.name.get(), "score": self.game.score(),
                  "difficulty": self.game.difficulty, "result": self.game.result}
        try:
            save_score(record)
        except (ValueError, OSError) as error:
            self.save_status.config(text=f"Could not save score: {error}", fg=RUST)
            self.save_button.pack(side="right")
        else:
            self.score_saved = True
            self.save_status.config(text="Score saved to leaderboard.", fg=GREEN)
            self.save_button.pack_forget()

    def show_leaderboard(self):
        self.clear_screen()
        self.heading("Leaderboard", "Top 10 scores for the selected rounds.")
        box = self.card()
        try:
            records = load_scores()
        except (ValueError, OSError) as error:
            self.label(box, str(error), 12, RUST, wraplength=540).pack(anchor="w")
        else:
            self.show_score_filters(box, records)
        ttk.Button(self.body, text="Main Menu", command=self.show_menu).pack(anchor="w", pady=(10, 0))

    def show_score_filters(self, box, records):
        controls = tk.Frame(box, bg=CARD)
        controls.pack(fill="x", pady=(0, 10))
        buttons = {}
        hide_losses = tk.BooleanVar(value=True)
        selected = "All"

        columns = ("Rank", "Player", "Difficulty", "Result", "Score")
        table = ttk.Treeview(box, columns=columns, show="headings")
        for column, width in zip(columns, (55, 170, 100, 80, 70)):
            table.heading(column, text=column, anchor="w")
            table.column(column, width=width, anchor="w", stretch=column == "Player")
        empty = self.label(box, "No scores here yet. Try another filter or play a round.", 12, MUTED)

        def refresh(level):
            nonlocal selected
            selected = level
            for name, button in buttons.items():
                button.configure(style="Primary.TButton" if name == level else "TButton")
            rows = leaderboard_rows(records, level, hide_losses.get())
            table.delete(*table.get_children())
            if not rows:
                table.pack_forget()
                empty.pack(anchor="w")
                return
            empty.pack_forget()
            table.configure(height=len(rows))
            for rank, row in enumerate(rows, 1):
                table.insert("", "end", values=(rank, row["name"], row["difficulty"],
                                                row["result"], row["score"]))
            table.pack(fill="x")

        for level in ("All", *BASE_POINTS):
            button = ttk.Button(controls, text=level, width=7,
                                command=lambda choice=level: refresh(choice))
            button.pack(side="left", padx=(0, 5))
            buttons[level] = button
        ttk.Checkbutton(controls, text="Hide losses", variable=hide_losses,
                        command=lambda: refresh(selected)).pack(side="right")
        refresh(selected)

    def show_help(self):
        self.clear_screen()
        self.heading("How to play")
        box = self.card()
        sections = [
            ("Guess a letter or the word", "Guess one letter to reveal every match, or enter the "
             "whole English word to win. Press Enter or click Guess."),
            ("Read the clues", "Every word has a free clue in Uzbek. On Easy, a second clue "
             "appears after two mistakes."),
            ("Watch your attempts", f"You have {MAX_MISTAKES} attempts. Each new wrong letter or "
             "word uses one. Invalid and repeated guesses are free."),
            ("Ask for a hint", f"Spend {HINT_COST} points once to see the first letter, examples and "
             "a live count of dictionary words that fit the board."),
            ("Earn a place on the board", f"Easy starts at {BASE_POINTS['Easy']} points, Medium at "
             f"{BASE_POINTS['Medium']}, and Hard at {BASE_POINTS['Hard']}. Each mistake costs "
             f"{MISTAKE_COST}. Win to keep your score. A loss scores zero. Restart or leave a "
             "round early to discard it."),
        ]
        for title, description in sections:
            self.label(box, title, 14, bold=True).pack(anchor="w")
            self.label(box, description, 12, MUTED, wraplength=545).pack(anchor="w", pady=(2, 9))
        ttk.Button(self.body, text="Main Menu", command=self.show_menu).pack(anchor="w", pady=14)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
