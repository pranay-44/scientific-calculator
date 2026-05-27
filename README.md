# ⚛ Scientific Calculator

A dark-themed scientific calculator web app built as a **single Python file** using Flask, NumPy, and Pandas.

---

## 🚀 Quick Start

```bash
# 1. Activate the virtual environment
c:\Scientific Calculator\venv\Scripts\activate

# 2. Run the app
python calculator.py
```

The browser will **open automatically** at `http://localhost:5000`.

---

## 📁 Project Structure

```
Scientific Calculator/
├── calculator.py       # Entire app — backend + embedded HTML/CSS/JS
├── README.md           # This file
├── requirements.txt    # Pip packages list
└── venv/               # Virtual environment (Flask, NumPy, Pandas)
```

---

## 🔧 Tech Stack

| Library    | Role                                              |
|------------|---------------------------------------------------|
| **Flask**  | Web server & API routes                           |
| **NumPy**  | All math — trig, log, sqrt, exp, power, abs       |
| **Pandas** | In-memory calculation history (DataFrame)         |
| **math**   | `factorial()` for large-integer support (stdlib)  |

---

## ✨ Features

- **Basic arithmetic** — `+`, `−`, `×`, `÷` with correct operator precedence
- **10 scientific functions** — sin, cos, tan (°), ln, log₁₀, √, eˣ, xⁿ, n!, |x|
- **Live history panel** — every calculation logged to a Pandas DataFrame
- **Clear history** — one button resets the DataFrame
- **Keyboard support** — digits, operators, `Enter` = calculate, `Esc` = clear, `Backspace` = delete
- **Auto-open browser** — launches `http://localhost:5000` on startup
- **No eval()** — safe recursive-descent parser, no arbitrary code execution

---

## 🌐 API Routes

| Method | Route        | Body                       | Response                         |
|--------|--------------|----------------------------|----------------------------------|
| GET    | `/`          | —                          | Full HTML page                   |
| POST   | `/calculate` | `{ "expression": "..." }` | `{ "result": "..." }` or error   |
| GET    | `/history`   | —                          | `[{ id, expression, result, timestamp }]` |
| POST   | `/clear`     | —                          | `{ "status": "cleared" }`        |

---

## ⚠️ Error Handling

| Situation                     | Message shown in display              |
|-------------------------------|---------------------------------------|
| Division by zero              | `Error: Cannot divide by zero`        |
| sqrt of a negative number     | `Error: Invalid input for sqrt`       |
| log / ln of zero or negative  | `Error: Invalid input for log`        |
| Factorial of float / negative | `Error: Factorial needs a positive integer` |
| Empty or malformed expression | `Error: Invalid expression`           |

---

## 🛠 Requirements

- Python 3.x (Anaconda or standard)
- Flask 3.x
- NumPy 2.x
- Pandas 3.x

Install all at once:

```bash
pip install flask numpy pandas
```

---

## 📌 Notes

- History is **in-memory only** — it resets when the server restarts.
- Flask runs in **debug mode** by default; set `debug=False` for production.
- All frontend code (HTML, CSS, JS) is embedded inside `calculator.py` as a triple-quoted string — no separate template files needed.
