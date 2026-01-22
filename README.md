# ✨ Crazy Smart To-Do — Tkinter Task Manager

A smart desktop To-Do application built with **Python Tkinter** that stores tasks in **JSON**, understands **natural language due dates**, auto-computes **priority**, and provides **reminder alerts** with a modern animated UI.

This project demonstrates GUI development, data handling, JSON storage, task management logic, and basic NLP parsing in Python.

---

## 🚀 Features

* Add, edit, delete, and mark tasks as done
* JSON-based persistent task storage
* Natural language due date parsing:

  * `tomorrow 9:00`
  * `in 2 hours`
  * `tonight`
  * `2025-11-20 14:30`
* Automatic task priority calculation
* Smart category suggestion based on task title
* Search tasks by title or notes
* Reminder system for due tasks
* Auto-check reminders every minute
* Beautiful animated Tkinter UI with gradient header
* Task detail view with notes

---

## 🛠️ Technologies Used

* Python
* Tkinter (GUI)
* JSON (Data storage)
* Datetime, Regex, OOP concepts

---

## 📂 Project Structure

```
├── main.py
├── tasks.json   (auto-generated)
└── README.md
```

---

## ▶️ How to Run

1. Make sure Python 3 is installed.
2. Clone the repository:

```
git clone https://github.com/sizzle-del/crazy-smart-todo.git
cd crazy-smart-todo
```

3. Run the application:

```
python main.py
```

The `tasks.json` file will be created automatically when you add tasks.

---

## 🧠 Concepts Demonstrated

* Object-Oriented Programming in Python
* GUI application development using Tkinter
* File & data handling using JSON
* Date & time manipulation
* Regular expressions for NLP-style input parsing
* Priority algorithms for task management
* Event-driven programming

---

## 📸 Screenshots

(Add screenshots of the app here after running it)

---

## 🎯 Future Improvements

* Dark/Light theme switch
* Export tasks to CSV
* Notification sounds
* Drag & drop task ordering

---

## 👨‍💻 Author

Akshat Sharma

---

This project was built as a learning exercise to practice Python GUI development and smart task management logic.
