import json
import os
import time
import re
import math
import tkinter as tk

from datetime import datetime, timedelta
from tkinter import ttk, messagebox, simpledialog, filedialog
from typing import Optional


TASKS_FILE = "tasks.json"


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def safe_load_json(path: str):
    if not os.path.exists(path):
        return []

    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print("Warning: could not load tasks file:", e)
        return []


def safe_save_json(path: str, data) -> None:
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print("Error saving tasks:", e)


class TaskManager:
    def __init__(self, filename: str = TASKS_FILE):
        self.filename = filename
        self.tasks = safe_load_json(filename)

    def _save(self) -> None:
        safe_save_json(self.filename, self.tasks)

    def add_task(
        self,
        title: str,
        category: str = "General",
        due: Optional[str] = None,
        notes: str = "",
    ) -> dict:
        task = {
            "id": int(time.time() * 1000),
            "title": title.strip(),
            "category": category.strip(),
            "notes": notes.strip(),
            "created_at": now_str(),
            "due": due if due else None,
            "done": False,
            "notified": False,
            "priority": 0,
        }

        self.tasks.append(task)
        self._save()
        return task

    def list_tasks(self, show_all: bool = False):
        if not self.tasks:
            return []

        out = []
        for t in self.tasks:
            if not show_all and t["done"]:
                continue
            out.append(t)

        return out

    def find_task(self, q: str):
        results = []

        if str(q).isdigit():
            for t in self.tasks:
                if str(t["id"]) == str(q):
                    results.append(t)
        else:
            s = q.lower()
            for t in self.tasks:
                if s in t["title"].lower() or s in t.get("notes", "").lower():
                    results.append(t)

        return results

    def mark_done(self, tid) -> bool:
        for t in self.tasks:
            if str(t["id"]) == str(tid):
                t["done"] = True
                self._save()
                return True
        return False

    def delete_task(self, tid) -> bool:
        before = len(self.tasks)
        self.tasks = [t for t in self.tasks if str(t["id"]) != str(tid)]

        if len(self.tasks) == before:
            return False

        self._save()
        return True

    def edit_task(self, tid, **kwargs) -> bool:
        for t in self.tasks:
            if str(t["id"]) == str(tid):
                for k, v in kwargs.items():
                    if k in t and v is not None:
                        t[k] = v
                self._save()
                return True
        return False

    def due_tasks_now(self):
        now = datetime.now()
        out = []

        for t in self.tasks:
            if t["done"]:
                continue
            if not t.get("due"):
                continue

            try:
                dt = datetime.strptime(t["due"], "%Y-%m-%d %H:%M")
                if dt <= now:
                    out.append(t)
            except Exception:
                continue

        return out


def parse_due_input_nlp(text: str) -> Optional[str]:
    if not text:
        return None

    text = text.strip().lower()

    if text in ("none", "no", "n", ""):
        return None

    try:
        dt = datetime.strptime(text, "%Y-%m-%d %H:%M")
        return dt.strftime("%Y-%m-%d %H:%M")
    except Exception:
        pass

    m = re.match(r"^(today|tomorrow)\s+(\d{1,2}:\d{2})$", text)
    if m:
        which, hhmm = m.groups()
        h, m2 = map(int, hhmm.split(":"))

        base = datetime.now().replace(second=0, microsecond=0)
        if which == "tomorrow":
            base += timedelta(days=1)

        return base.replace(hour=h, minute=m2).strftime("%Y-%m-%d %H:%M")

    m = re.match(r"in\s+(\d+)\s*(hour|hours|hr|hrs)", text)
    if m:
        val = int(m.group(1))
        dt = datetime.now() + timedelta(hours=val)
        return dt.strftime("%Y-%m-%d %H:%M")

    m = re.match(r"in\s+(\d+)\s*(minute|minutes|min|mins)", text)
    if m:
        val = int(m.group(1))
        dt = datetime.now() + timedelta(minutes=val)
        return dt.strftime("%Y-%m-%d %H:%M")

    if text in ("tomorrow morning", "tomorrow am"):
        base = datetime.now().replace(second=0, microsecond=0) + timedelta(days=1)
        dt = base.replace(hour=9, minute=0)
        return dt.strftime("%Y-%m-%d %H:%M")

    if text in ("tonight", "today night"):
        base = datetime.now().replace(second=0, microsecond=0)
        dt = base.replace(hour=21, minute=0)
        return dt.strftime("%Y-%m-%d %H:%M")

    m = re.match(r"^(\d{1,2}:\d{2})$", text)
    if m:
        h, mm = map(int, m.group(1).split(":"))
        base = datetime.now().replace(second=0, microsecond=0)
        return base.replace(hour=h, minute=mm).strftime("%Y-%m-%d %H:%M")

    return None


def suggest_category(title: str) -> str:
    s = title.lower()

    if any(w in s for w in ("buy", "purchase", "grocery", "milk", "eggs", "bread")):
        return "Groceries"

    if any(w in s for w in ("call", "email", "message", "meet", "zoom")):
        return "Communications"

    if any(w in s for w in ("pay", "bill", "invoice", "rent")):
        return "Finance"

    if any(w in s for w in ("read", "study", "homework", "assignment")):
        return "Study"

    return "General"


def compute_priority(task: dict) -> int:
    score = 0

    if task.get("due"):
        try:
            dt = datetime.strptime(task["due"], "%Y-%m-%d %H:%M")
            delta = dt - datetime.now()
            minutes = delta.total_seconds() / 60

            if minutes < 0:
                score += 100
            else:
                score += max(0, int(200 - minutes / 5))
        except Exception:
            pass

    if any(w in task["title"].lower() for w in ("urgent", "asap", "now")):
        score += 50

    return score


class CrazyToDoApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("✨ CRAZY SMART TO-DO — AKSHAT'S EDITION ✨")
        self.root.geometry("980x640")
        self.root.minsize(780, 520)

        self.manager = TaskManager()
        self.theme = "neon"
        self.auto_check = tk.BooleanVar(value=False)
        self.pulse_phase = 0.0

        self._after_id = None

        self.setup_styles()
        self.create_widgets()
        self.refresh_task_list()
        self.animate()

    def setup_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")

        default_font = ("Segoe UI", 10)
        self.root.option_add("*Font", default_font)

    def create_widgets(self) -> None:
        top = tk.Frame(self.root, height=140)
        top.pack(fill=tk.X, side=tk.TOP)

        self.canvas_top = tk.Canvas(top, height=140, highlightthickness=0)
        self.canvas_top.pack(fill=tk.BOTH, expand=True)
        self.canvas_top.bind("<Configure>", self.draw_top_gradient)

        self.title_lbl = tk.Label(
            self.canvas_top,
            text="CRAZY SMART TO-DO",
            font=("Impact", 26, "bold"),
            fg="white",
        )
        self.canvas_top.create_window(40, 40, anchor="nw", window=self.title_lbl)

        self.subtitle_lbl = tk.Label(
            self.canvas_top,
            text="Let AI help you remember. (No threads, pure magic)",
            font=("Segoe UI", 10),
            fg="white",
        )
        self.canvas_top.create_window(42, 78, anchor="nw", window=self.subtitle_lbl)

        controls = tk.Frame(self.root)
        controls.pack(fill=tk.X, padx=12, pady=8)

        self.entry_title = tk.Entry(controls, font=("Segoe UI", 12))
        self.entry_title.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.entry_title.insert(0, "e.g. Buy milk at store")
        self.entry_title.bind(
            "<FocusIn>",
            lambda e: self.clear_placeholder(e, "e.g. Buy milk at store"),
        )

        self.entry_due = tk.Entry(controls, width=22)
        self.entry_due.pack(side=tk.LEFT, padx=(0, 8))
        self.entry_due.insert(
            0,
            "due: e.g. tomorrow 9:00 or 2025-11-20 14:30",
        )
        self.entry_due.bind(
            "<FocusIn>",
            lambda e: self.clear_placeholder(
                e,
                "due: e.g. tomorrow 9:00 or 2025-11-20 14:30",
            ),
        )

        self.cat_combo = ttk.Combobox(
            controls,
            width=16,
            values=["General", "Groceries", "Work", "Study", "Finance", "Communications"],
        )
        self.cat_combo.set("General")
        self.cat_combo.pack(side=tk.LEFT, padx=(0, 8))

        add_btn = tk.Button(
            controls,
            text="➕ Add",
            command=self.on_add,
            font=("Segoe UI", 11, "bold"),
        )
        add_btn.pack(side=tk.LEFT)

        center = tk.PanedWindow(
            self.root,
            sashrelief=tk.RAISED,
            sashwidth=8,
            orient=tk.HORIZONTAL,
        )
        center.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)

        left_frame = tk.Frame(center)
        center.add(left_frame, minsize=420)

        toolbar = tk.Frame(left_frame)
        toolbar.pack(fill=tk.X)

        self.search_var = tk.StringVar()

        tk.Entry(toolbar, textvariable=self.search_var).pack(
            side=tk.LEFT,
            fill=tk.X,
            expand=True,
        )
        tk.Button(toolbar, text="Search", command=self.on_search).pack(
            side=tk.LEFT,
            padx=4,
        )
        tk.Button(
            toolbar,
            text="All",
            command=lambda: self.refresh_task_list(show_all=True),
        ).pack(side=tk.LEFT)

        tk.Checkbutton(
            toolbar,
            text="Auto-check reminders",
            variable=self.auto_check,
            command=self.toggle_auto_check,
        ).pack(side=tk.LEFT, padx=8)

        self.tree = ttk.Treeview(
            left_frame,
            columns=("cat", "due", "priority"),
            show="headings",
            selectmode="browse",
        )
        self.tree.heading("cat", text="Category")
        self.tree.heading("due", text="Due")
        self.tree.heading("priority", text="Prio")
        self.tree.column("cat", width=120, anchor="center")
        self.tree.column("due", width=160, anchor="center")
        self.tree.column("priority", width=60, anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True, pady=6)
        self.tree.bind("<Double-1>", self.on_tree_double)

        right_frame = tk.Frame(center)
        center.add(right_frame, minsize=320)

        self.detail_card = tk.LabelFrame(
            right_frame,
            text="Task Details",
            padx=8,
            pady=8,
        )
        self.detail_card.pack(fill=tk.BOTH, expand=True)

        self.detail_title = tk.Label(
            self.detail_card,
            text="—",
            font=("Segoe UI", 14, "bold"),
        )
        self.detail_title.pack(anchor="w")

        self.detail_meta = tk.Label(
            self.detail_card,
            text="",
            font=("Segoe UI", 10),
        )
        self.detail_meta.pack(anchor="w")

        self.detail_notes = tk.Text(
            self.detail_card,
            height=8,
            wrap=tk.WORD,
        )
        self.detail_notes.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        btns = tk.Frame(self.detail_card)
        btns.pack(fill=tk.X, pady=6)

        tk.Button(btns, text="Mark Done ✅", command=self.on_mark_done).pack(
            side=tk.LEFT,
            padx=4,
        )
        tk.Button(btns, text="Edit ✏️", command=self.on_edit).pack(
            side=tk.LEFT,
            padx=4,
        )
        tk.Button(btns, text="Delete 🗑️", command=self.on_delete).pack(
            side=tk.LEFT,
            padx=4,
        )
        tk.Button(
            btns,
            text="Check Reminders 🔔",
            command=self.check_reminders_now,
        ).pack(side=tk.RIGHT, padx=4)

        footer = tk.Frame(self.root, height=36)
        footer.pack(fill=tk.X, side=tk.BOTTOM)

        self.status_lbl = tk.Label(
            footer,
            text=f"Loaded {len(self.manager.tasks)} tasks — {now_str()}",
        )
        self.status_lbl.pack(side=tk.LEFT, padx=8)

        self.pulse_canvas = tk.Canvas(
            footer,
            width=36,
            height=24,
            highlightthickness=0,
        )
        self.pulse_canvas.pack(side=tk.RIGHT, padx=10)

    def clear_placeholder(self, event, placeholder: str) -> None:
        w = event.widget
        if w.get() == placeholder:
            w.delete(0, tk.END)

    def draw_top_gradient(self, event=None) -> None:
        c = self.canvas_top
        c.delete("_grad")

        w = c.winfo_width()
        h = c.winfo_height()

        for i in range(w):
            r = int(100 + 155 * math.sin((i / w) * math.pi))
            g = int(50 + 180 * math.cos((i / w) * math.pi / 2))
            b = int(150 + 100 * math.sin((i / w) * math.pi / 3))
            color = f"#{r:02x}{g:02x}{b:02x}"

            c.create_line(i, 0, i, h, fill=color, tags=("_grad",))

    def animate(self) -> None:
        self.pulse_phase += 0.06
        self.draw_pulse()

        col = int((math.sin(self.pulse_phase) + 1) * 127)
        col_hex = f"#{col:02x}{(255 - col):02x}{(col // 2 + 80):02x}"

        self.title_lbl.config(fg=col_hex)
        self.root.after(80, self.animate)

    def draw_pulse(self) -> None:
        c = self.pulse_canvas
        c.delete("all")

        x0, y0 = 18, 12
        r = 8 + (math.sin(self.pulse_phase) + 1) * 3

        c.create_oval(x0 - r, y0 - r, x0 + r, y0 + r, fill="", outline="#ff4d4d")
        c.create_oval(x0 - 4, y0 - 4, x0 + 4, y0 + 4, fill="#ff4d4d", outline="")

    def refresh_task_list(self, show_all: bool = False) -> None:
        for i in self.tree.get_children():
            self.tree.delete(i)

        tasks = self.manager.list_tasks(show_all=show_all)

        for t in tasks:
            t["priority"] = compute_priority(t)

        tasks.sort(key=lambda x: (-x.get("priority", 0), x.get("done", False)))

        for t in tasks:
            title = f"✓ {t['title']}" if t["done"] else t["title"]
            due = t.get("due") or "—"
            prio = t.get("priority", 0)

            self.tree.insert(
                "",
                "end",
                iid=str(t["id"]),
                values=(t["category"], due, prio),
                text=title,
            )

        self.status_lbl.config(
            text=f"Loaded {len(self.manager.tasks)} tasks — {now_str()}",
        )

    def on_add(self) -> None:
        title = self.entry_title.get().strip()

        if not title or title.startswith("e.g."):
            messagebox.showwarning("Missing", "Please enter a task title.")
            return

        due_raw = self.entry_due.get().strip()
        due = parse_due_input_nlp(due_raw)

        if due_raw and due is None:
            try:
                dt = datetime.strptime(due_raw, "%Y-%m-%d %H:%M")
                due = dt.strftime("%Y-%m-%d %H:%M")
            except Exception:
                due = None

        cat = self.cat_combo.get() or suggest_category(title)
        task = self.manager.add_task(title=title, category=cat, due=due, notes="")

        task["priority"] = compute_priority(task)

        if self.cat_combo.get() == "General":
            suggested = suggest_category(title)
            if suggested != "General":
                if messagebox.askyesno(
                    "AI Suggestion",
                    f"Suggest category '{suggested}' for this task?",
                ):
                    task["category"] = suggested
                    self.manager._save()

        self.refresh_task_list()
        self.entry_title.delete(0, tk.END)
        self.entry_due.delete(0, tk.END)

    def on_search(self) -> None:
        q = self.search_var.get().strip()

        if not q:
            self.refresh_task_list()
            return

        results = self.manager.find_task(q)

        for i in self.tree.get_children():
            self.tree.delete(i)

        for t in results:
            t["priority"] = compute_priority(t)
            due = t.get("due") or "—"
            prio = t.get("priority", 0)

            self.tree.insert(
                "",
                "end",
                iid=str(t["id"]),
                values=(t["category"], due, prio),
                text=t["title"],
            )

    def on_tree_double(self, event) -> None:
        sel = self.tree.selection()
        if not sel:
            return

        tid = sel[0]
        task = next(
            (t for t in self.manager.tasks if str(t["id"]) == str(tid)),
            None,
        )

        if not task:
            return

        self.show_task_details(task)

    def show_task_details(self, task: dict) -> None:
        self.current_task = task

        self.detail_title.config(text=task["title"])

        meta = (
            f"Category: {task['category']}  •  "
            f"Created: {task['created_at']}  •  "
            f"Due: {task.get('due') or '—'}"
        )
        self.detail_meta.config(text=meta)

        self.detail_notes.delete("1.0", tk.END)
        self.detail_notes.insert(tk.END, task.get("notes", ""))

    def on_mark_done(self) -> None:
        if not getattr(self, "current_task", None):
            messagebox.showinfo(
                "Select",
                "Select a task first by double-clicking it",
            )
            return

        self.manager.mark_done(self.current_task["id"])
        self.refresh_task_list()
        messagebox.showinfo("Done", "Marked done 🎉")

    def on_delete(self) -> None:
        if not getattr(self, "current_task", None):
            messagebox.showinfo(
                "Select",
                "Select a task first by double-clicking it",
            )
            return

        if messagebox.askyesno("Confirm", "Delete this task?"):
            self.manager.delete_task(self.current_task["id"])
            self.refresh_task_list()
            self.detail_title.config(text="—")
            self.detail_notes.delete("1.0", tk.END)

    def on_edit(self) -> None:
        if not getattr(self, "current_task", None):
            messagebox.showinfo(
                "Select",
                "Select a task first by double-clicking it",
            )
            return

        t = self.current_task

        new_title = simpledialog.askstring(
            "Edit title",
            "New title:",
            initialvalue=t["title"],
        )
        if new_title is None:
            return

        new_cat = simpledialog.askstring(
            "Edit category",
            "Category:",
            initialvalue=t["category"],
        )

        new_due_raw = simpledialog.askstring(
            "Edit due",
            "Due (nlp allowed e.g. tomorrow 9:00):",
            initialvalue=str(t.get("due") or ""),
        )
        new_due = parse_due_input_nlp(new_due_raw) if new_due_raw else None

        new_notes = simpledialog.askstring(
            "Notes",
            "Notes:",
            initialvalue=t.get("notes", ""),
        )

        kwargs = {}
        if new_title:
            kwargs["title"] = new_title
        if new_cat is not None:
            kwargs["category"] = new_cat
        if new_due is not None:
            kwargs["due"] = new_due
        if new_notes is not None:
            kwargs["notes"] = new_notes

        if kwargs:
            self.manager.edit_task(t["id"], **kwargs)
            self.refresh_task_list()

    def check_reminders_now(self) -> None:
        due = self.manager.due_tasks_now()

        if not due:
            messagebox.showinfo("Reminders", "No reminders now.")
            return

        txt = "DUE TASKS:\n\n"
        for t in due:
            txt += (
                f"- {t['title']} "
                f"(Category: {t['category']}, Due: {t['due']})\n"
            )

        for t in due:
            iid = str(t["id"])
            if iid in self.tree.get_children():
                self.tree.selection_set(iid)
                self.tree.see(iid)

        messagebox.showwarning("REMINDERS 🔔", txt)

    def toggle_auto_check(self) -> None:
        if self.auto_check.get():
            self.periodic_check()
        else:
            if self._after_id:
                self.root.after_cancel(self._after_id)
                self._after_id = None

    def periodic_check(self) -> None:
        self.check_reminders_now()
        self._after_id = self.root.after(60 * 1000, self.periodic_check)


if __name__ == "__main__":
    root = tk.Tk()
    app = CrazyToDoApp(root)
    root.mainloop()
