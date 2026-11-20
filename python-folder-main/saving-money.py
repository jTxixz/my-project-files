import tkinter as tk
from tkinter import *
from tkinter import messagebox, ttk
from tkmacosx import Button as macbutton
import mysql.connector
from datetime import datetime

DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "jonathan098",
    "database": "SAVEMONEY_DB"
}

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)

class MoneyTrackerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Money Tracker")
        self.root.geometry("680x820")
        self.root.config(bg="white")

        self.balance = self.load_balance()
        self.goal_amount = None
        self.ensure_goal_table()
        self.ensure_date_column()
        self.goal_amount = self.load_goal_amount()
        self.goal_reached_notified = bool(
            self.goal_amount is not None and self.goal_amount > 0 and self.balance >= self.goal_amount
        )

        self.root.protocol("WM_DELETE_WINDOW", self.root.destroy)

        # ── Title ──────────────────────────────────────────────────────────
        Label(root, text="Money Tracker", font=("Helvetica", 24, "bold"),
            bg="white", fg="#333333").pack(pady=20)

        # ── Balance ────────────────────────────────────────────────────────
        self.balance_label = Label(root, text=f"Current Balance: ${self.balance:.2f}",
                                font=("Helvetica", 18, "bold"), bg="white", fg="#4CAF50")
        self.balance_label.pack(pady=5)

        # ── Amount Input ───────────────────────────────────────────────────
        self.input_frame = Frame(root, bg="white")
        self.input_frame.pack(pady=10)

        Label(self.input_frame, text="Amount: $", font=("Helvetica", 14),
            bg="white", fg="#333333").grid(row=0, column=0, padx=5)
        self.amount_entry = Entry(self.input_frame, font=("Helvetica", 14), width=12,
                                highlightthickness=1, highlightbackground="#cccccc")
        self.amount_entry.grid(row=0, column=1, padx=5)
        self.amount_entry.bind("<Return>", lambda e: self.add_money())

        # ── Goal Frame ─────────────────────────────────────────────────────
        self.goal_frame = Frame(root, bg="white")
        self.goal_frame.pack(pady=8)

        Label(self.goal_frame, text="Goal Amount: $", font=("Helvetica", 12),
            bg="white", fg="#333333").grid(row=0, column=0, padx=5, pady=3, sticky="e")
        self.goal_amount_entry = Entry(self.goal_frame, font=("Helvetica", 12), width=15,
                                    highlightthickness=1, highlightbackground="#cccccc")
        self.goal_amount_entry.grid(row=0, column=1, padx=5, pady=3)
        macbutton(self.goal_frame, text="Set Goal", bg="#2196F3", fg="white",
                font=("Helvetica", 12, "bold"), borderless=1,
                command=self.set_goal).grid(row=0, column=2, padx=10, pady=3, ipady=3, ipadx=5)

        # ── Goal Status ────────────────────────────────────────────────────
        self.goal_status_label = Label(root, text="No goal set yet.",
                                    font=("Helvetica", 12), bg="white", fg="#555555")
        self.goal_status_label.pack(pady=4)

        # ── Progress Bar ───────────────────────────────────────────────────
        self.progress_frame = Frame(root, bg="white")
        self.progress_frame.pack(pady=6, padx=30, fill="x")

        self.progress_percent_label = Label(self.progress_frame,
                                            text="Savings Progress: Set a goal to track progress",
                                            font=("Helvetica", 11), bg="white", fg="#555555")
        self.progress_percent_label.pack(anchor="w")

        self.progress_bar_container = Frame(self.progress_frame, bg="white")
        self.progress_bar_container.pack(fill="x", pady=(4, 0))

        self.progress_canvas = Canvas(
            self.progress_bar_container,
            height=42,
            bg="white",
            bd=0,
            highlightthickness=0
        )
        self.progress_canvas.pack(side="left", fill="x", expand=True)
        self.progress_canvas.bind("<Configure>", lambda _event: self.update_progress_bar())

        self.progress_value_label = Label(
            self.progress_bar_container,
            text="0%",
            font=("Helvetica", 11, "bold"),
            bg="white",
            fg="#555555",
            width=5,
            anchor="e"
        )
        self.progress_value_label.pack(side="right", padx=(8, 0))

        style = ttk.Style()
        style.theme_use("clam")

        # ── Action Buttons ─────────────────────────────────────────────────
        self.button_frame = Frame(root, bg="white")
        self.button_frame.pack(pady=15)

        macbutton(self.button_frame, text="Add Money", bg="#4CAF50", fg="white",
                font=("Helvetica", 14, "bold"), borderless=1,
                command=self.add_money).grid(row=0, column=0, padx=10, ipady=5, ipadx=5)

        macbutton(self.button_frame, text="Spend Money", bg="#F44336", fg="white",
                font=("Helvetica", 14, "bold"), borderless=1,
                command=self.remove_money).grid(row=0, column=1, padx=10, ipady=5, ipadx=5)

        macbutton(self.button_frame, text="Reset", bg="#FF9800", fg="white",
                font=("Helvetica", 14, "bold"), borderless=1,
                command=self.reset_money).grid(row=0, column=2, padx=10, ipady=5, ipadx=5)

        # ── Transaction History ────────────────────────────────────────────
        self.history_frame = Frame(root, bg="white")
        self.history_frame.pack(pady=8, padx=20, fill="both", expand=True)

        Label(self.history_frame, text="Transaction History", font=("Helvetica", 14, "bold"),
            bg="white", fg="#333333").pack(anchor="w", pady=(0, 6))

        tree_container = Frame(self.history_frame, bg="white")
        tree_container.pack(fill="both", expand=True)

        columns = ("Date", "Description", "Amount")
        self.tree = ttk.Treeview(tree_container, columns=columns, show="headings", height=9)
        self.tree.heading("Date",        text="📅  Date")
        self.tree.heading("Description", text="📝  Description")
        self.tree.heading("Amount",      text="💰  Amount")
        self.tree.column("Date",        width=190, anchor="center")
        self.tree.column("Description", width=200, anchor="center")
        self.tree.column("Amount",      width=130, anchor="center")

        style.configure("Treeview",
                        background="white", fieldbackground="white",
                        foreground="#333333", rowheight=30,
                        font=("Helvetica", 11))
        style.configure("Treeview.Heading",
                        font=("Helvetica", 12, "bold"),
                        background="#f5f5f5", foreground="#333333")
        style.map("Treeview", background=[("selected", "#e3f2fd")])

        self.tree.tag_configure("income",  foreground="#2e7d32")
        self.tree.tag_configure("expense", foreground="#c62828")

        scrollbar = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # ── Init UI ────────────────────────────────────────────────────────
        self.update_balance_label()
        self.update_goal_status()
        self.update_progress_bar()
        self.refresh_transaction_history()

        if self.goal_amount is not None:
            self.goal_amount_entry.delete(0, tk.END)
            self.goal_amount_entry.insert(0, f"{self.goal_amount:.2f}")

    def parse_amount_input(self, raw_text):
        """Parse amounts like 1500, 1.5k, 2m, 3b into a float."""
        text = raw_text.strip().lower()
        if not text:
            raise ValueError("empty")

        multipliers = {
            "k": 1_000,
            "m": 1_000_000,
            "b": 1_000_000_000,
        }

        suffix = text[-1]
        if suffix in multipliers:
            number_part = text[:-1].strip()
            if not number_part:
                raise ValueError("missing number")
            return float(number_part) * multipliers[suffix]

        return float(text)

    # ── DB Helpers ─────────────────────────────────────────────────────────

    def ensure_date_column(self):
        """Add TXN_DATE column to SAVEMONEY if it does not already exist.
        Uses INFORMATION_SCHEMA for compatibility with all MySQL versions."""
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = %s
                AND TABLE_NAME   = 'SAVEMONEY'
                AND COLUMN_NAME  = 'TXN_DATE'
            """, (DB_CONFIG["database"],))
            column_exists = cursor.fetchone()[0]
            if not column_exists:
                cursor.execute(
                    "ALTER TABLE SAVEMONEY ADD COLUMN TXN_DATE DATETIME DEFAULT CURRENT_TIMESTAMP"
                )
                conn.commit()
            cursor.close()
            conn.close()
        except mysql.connector.Error as e:
            messagebox.showerror("DB Error", f"Could not add date column:\n{e}")

    def load_balance(self):
        """Calculate current balance as the SUM of all amounts in the DB."""
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT COALESCE(SUM(AMOUNT), 0.00) FROM SAVEMONEY")
            result = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            return float(result)
        except mysql.connector.Error as e:
            messagebox.showerror("DB Error", f"Could not load balance:\n{e}")
            return 0.0

    def load_transactions(self):
        """Fetch all transactions ordered by most recent first."""
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT TXN_DATE, DESCRIPTION, AMOUNT FROM SAVEMONEY ORDER BY ID DESC")
            rows = cursor.fetchall()
            cursor.close()
            conn.close()
            return rows
        except mysql.connector.Error as e:
            messagebox.showerror("DB Error", f"Could not load transactions:\n{e}")
            return []

    def insert_transaction(self, amount, description):
        """Insert one row into SAVEMONEY and return True on success."""
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO SAVEMONEY (AMOUNT, DESCRIPTION, TXN_DATE) VALUES (%s, %s, %s)",
                (amount, description, datetime.now())
            )
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except mysql.connector.Error as e:
            messagebox.showerror("DB Error", f"Could not save transaction:\n{e}")
            return False

    def delete_all_transactions(self):
        """Delete every row from SAVEMONEY (used by Reset)."""
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM SAVEMONEY")
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except mysql.connector.Error as e:
            messagebox.showerror("DB Error", f"Could not reset:\n{e}")
            return False

    def ensure_goal_table(self):
        """Create goal table if it does not already exist."""
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS SAVEMONEY_GOAL (
                    ID TINYINT PRIMARY KEY,
                    GOAL_AMOUNT DECIMAL(10,2) NOT NULL
                )
            """)
            conn.commit()
            cursor.close()
            conn.close()
        except mysql.connector.Error as e:
            messagebox.showerror("DB Error", f"Could not prepare goal storage:\n{e}")

    def load_goal_amount(self):
        """Load saved goal amount from DB."""
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT GOAL_AMOUNT FROM SAVEMONEY_GOAL WHERE ID = 1")
            row = cursor.fetchone()
            cursor.close()
            conn.close()
            return float(row[0]) if row else None
        except mysql.connector.Error as e:
            messagebox.showerror("DB Error", f"Could not load goal:\n{e}")
            return None

    def save_goal_amount(self, goal_amount):
        """Insert or update the goal amount in DB."""
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO SAVEMONEY_GOAL (ID, GOAL_AMOUNT)
                VALUES (1, %s)
                ON DUPLICATE KEY UPDATE GOAL_AMOUNT = VALUES(GOAL_AMOUNT)
                """,
                (goal_amount,)
            )
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except mysql.connector.Error as e:
            messagebox.showerror("DB Error", f"Could not save goal:\n{e}")
            return False

    def clear_goal_amount(self):
        """Remove saved goal from DB."""
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM SAVEMONEY_GOAL WHERE ID = 1")
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except mysql.connector.Error as e:
            messagebox.showerror("DB Error", f"Could not clear goal:\n{e}")
            return False

    # ── UI Updates ─────────────────────────────────────────────────────────

    def refresh_transaction_history(self):
        """Reload and display all transactions in the Treeview."""
        for row in self.tree.get_children():
            self.tree.delete(row)

        for txn_date, description, amount in self.load_transactions():
            amount_val = float(amount)
            if txn_date:
                date_str = txn_date.strftime("%Y-%m-%d  %H:%M") if isinstance(txn_date, datetime) else str(txn_date)
            else:
                date_str = "—"
            amount_str = f"+${amount_val:.2f}" if amount_val >= 0 else f"-${abs(amount_val):.2f}"
            tag = "income" if amount_val >= 0 else "expense"
            self.tree.insert("", "end", values=(date_str, description, amount_str), tags=(tag,))

    def update_progress_bar(self):
        """Update the savings goal progress bar and its label."""
        bar_width = self.progress_canvas.winfo_width()
        bar_height = self.progress_canvas.winfo_height()
        if bar_width <= 1:
            bar_width = 380
        if bar_height <= 1:
            bar_height = 42

        bar_top = 14
        bar_bottom = min(bar_height - 8, 34)
        radius = max(4, (bar_bottom - bar_top) // 2)
        x0, y0, x1, y1 = 2, bar_top, max(bar_width - 2, 6), max(bar_bottom, bar_top + 6)

        self.progress_canvas.delete("all")
        self._draw_rounded_rect(self.progress_canvas, x0, y0, x1, y1, radius, "#e6e6e6")
        self._draw_progress_markers(x0, y0, x1, y1)

        if self.goal_amount is None or self.goal_amount <= 0:
            self.progress_value_label.config(text="0%", fg="#555555")
            self.goal_reached_notified = False
            self.progress_percent_label.config(
                text="Savings Progress: Set a goal to track progress", fg="#555555")
            return

        pct = min((self.balance / self.goal_amount) * 100, 100)
        goal_reached_now = pct >= 100

        if goal_reached_now:
            color = "#4CAF50"
        elif pct >= 60:
            color = "#2196F3"
        elif pct >= 30:
            color = "#FF9800"
        else:
            color = "#F44336"

        filled_width = x0 + ((x1 - x0) * (pct / 100.0))
        if filled_width > x0:
            self._draw_rounded_rect(self.progress_canvas, x0, y0, filled_width, y1, radius, color)
            self._draw_progress_markers(x0, y0, x1, y1)

        self.progress_value_label.config(text=f"{pct:.0f}%", fg=color)
        self.progress_percent_label.config(
            text=f"Savings Progress: {pct:.1f}%   (${self.balance:.2f} / ${self.goal_amount:.2f})",
            fg=color
        )

        if goal_reached_now and not self.goal_reached_notified:
            if self.clear_goal_amount():
                self.goal_reached_notified = True
                messagebox.showinfo("Congratulations!", "Congrats! You just reached your goal amount!")
                self.goal_amount = None
                self.goal_amount_entry.delete(0, tk.END)
                self.update_goal_status()
                self.update_progress_bar()
        elif not goal_reached_now:
            self.goal_reached_notified = False

    def _draw_rounded_rect(self, canvas, x0, y0, x1, y1, radius, color):
        """Draw a filled rounded rectangle on the given canvas."""
        radius = max(1, min(radius, int((x1 - x0) / 2), int((y1 - y0) / 2)))
        points = [
            x0 + radius, y0,
            x1 - radius, y0,
            x1, y0,
            x1, y0 + radius,
            x1, y1 - radius,
            x1, y1,
            x1 - radius, y1,
            x0 + radius, y1,
            x0, y1,
            x0, y1 - radius,
            x0, y0 + radius,
            x0, y0,
        ]
        canvas.create_polygon(points, smooth=True, fill=color, outline=color)

    def _draw_progress_markers(self, x0, y0, x1, y1):
        """Draw 25/50/75 marks and 100% label on the progress bar."""
        marker_color = "#8a8a8a"
        label_y = max(4, y0 - 7)
        for mark in (25, 50, 75):
            mx = x0 + (x1 - x0) * (mark / 100.0)
            self.progress_canvas.create_line(mx, y0 + 2, mx, y1 - 2, fill="#ffffff", width=1)
            self.progress_canvas.create_text(
                mx, label_y, text=f"{mark}%", fill=marker_color, font=("Helvetica", 9)
            )

        self.progress_canvas.create_text(
            x1, label_y, text="100%", fill=marker_color, font=("Helvetica", 9, "bold"), anchor="e"
        )

    def update_balance_label(self):
        color = "#4CAF50" if self.balance >= 0 else "#F44336"
        self.balance_label.config(text=f"Current Balance: ${self.balance:.2f}", fg=color)

    def update_goal_status(self):
        if self.goal_amount is None:
            self.goal_status_label.config(text="No goal set yet.", fg="#555555")
            return
        needed = self.goal_amount - self.balance
        if needed > 0:
            self.goal_status_label.config(
                text=f"Goal: ${self.goal_amount:.2f}  |  You need ${needed:.2f} more.",
                fg="#FF9800"
            )
        else:
            self.goal_status_label.config(
                text=f"🎉 Goal reached! You have ${abs(needed):.2f} extra.",
                fg="#4CAF50"
            )

    # ── Actions ────────────────────────────────────────────────────────────

    def set_goal(self):
        goal_text = self.goal_amount_entry.get().strip()
        try:
            goal_amount = self.parse_amount_input(goal_text)
            if goal_amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid Goal",
                "Please enter a valid goal amount greater than zero (e.g., 1000, 1k, 10.5k, 1m)."
            )
            return
        if self.save_goal_amount(goal_amount):
            self.goal_amount = goal_amount
            self.update_goal_status()
            self.update_progress_bar()
            messagebox.showinfo("Goal Set", f"Goal saved: ${self.goal_amount:.2f}")

    def get_amount(self):
        try:
            amount = self.parse_amount_input(self.amount_entry.get())
            if amount <= 0:
                messagebox.showerror("Invalid Input", "Please enter a positive amount greater than zero.")
                return None
            return amount
        except ValueError:
            messagebox.showerror(
                "Invalid Input",
                "Please enter a valid amount (e.g., 1000, 1k, 10.5k, 1m)."
            )
            return None

    def _refresh_all(self):
        self.update_balance_label()
        self.update_goal_status()
        self.update_progress_bar()
        self.refresh_transaction_history()
        self.amount_entry.delete(0, tk.END)

    def add_money(self):
        amount = self.get_amount()
        if amount is not None:
            if self.insert_transaction(amount, "Added"):
                self.balance += amount
                self._refresh_all()

    def remove_money(self):
        amount = self.get_amount()
        if amount is not None:
            if amount > self.balance:
                messagebox.showwarning("Insufficient Funds",
                    f"You only have ${self.balance:.2f} available. Cannot withdraw ${amount:.2f}.")
            else:
                if messagebox.askokcancel("Confirm Spend", f"Are u sure u want to spend ${amount:.2f}?"):
                    if self.insert_transaction(-amount, "Spent"):
                        self.balance -= amount
                        self._refresh_all()
                        messagebox.showinfo("Success", f"You have withdrawn ${amount:.2f}")
                else:
                    messagebox.showinfo("Cancelled", "Spend cancelled.")

    def reset_money(self):
        if messagebox.askokcancel("Reset", "Are u sure u want to reset ur amount?"):
            if self.delete_all_transactions():
                self.balance = 0.0
                self._refresh_all()
                messagebox.showinfo("Reset", "Balance has been reset to $0.00")

if __name__ == "__main__":
    root = tk.Tk()
    app = MoneyTrackerApp(root)
    root.mainloop()