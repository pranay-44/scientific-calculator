"""
Scientific Calculator v1.0
Single-file Python web app — Flask + NumPy + Pandas
Run: python calculator.py → http://localhost:5000
"""

from flask import Flask, request, jsonify
import numpy as np
import pandas as pd
from math import factorial
from datetime import datetime
import webbrowser
import threading

# ──────────────────────────────────────────────
# Flask app & in-memory history
# ──────────────────────────────────────────────
app = Flask(__name__)
history_df = pd.DataFrame(columns=["id", "expression", "result", "timestamp"])


# ──────────────────────────────────────────────
# Calculation engine — all math goes through numpy
# ──────────────────────────────────────────────
def calculate(expression, value=None):
    """
    Receives an expression string, maps it to the correct numpy function,
    runs it, and returns the result or an error message.
    No eval() is used anywhere.
    """
    expr = expression.strip()

    # ── Scientific / unary functions ────────────
    def _safe_log(x):
        if x <= 0:
            raise ValueError("Invalid input for log")
        return float(np.log(x))

    def _safe_log10(x):
        if x <= 0:
            raise ValueError("Invalid input for log")
        return float(np.log10(x))

    def _safe_sqrt(x):
        if x < 0:
            raise ValueError("Invalid input for sqrt")
        return float(np.sqrt(x))

    def _safe_factorial(x):
        if x < 0 or x != int(x):
            raise ValueError("Factorial needs a positive integer")
        return float(factorial(int(x)))

    unary_ops = {
        "sin":       lambda x: float(np.sin(np.radians(x))),
        "cos":       lambda x: float(np.cos(np.radians(x))),
        "tan":       lambda x: float(np.tan(np.radians(x))),
        "log":       _safe_log,
        "log10":     _safe_log10,
        "sqrt":      _safe_sqrt,
        "exp":       lambda x: float(np.exp(x)),
        "abs":       lambda x: float(np.abs(x)),
        "factorial": _safe_factorial,
    }

    # ── Safe tokenised parser ──
    try:
        result = _parse_arithmetic(expr, unary_ops)
        return {"result": result}
    except ZeroDivisionError:
        return {"error": "Error: Cannot divide by zero"}
    except ValueError as e:
        return {"error": f"Error: {e}"}
    except Exception:
        return {"error": "Error: Invalid expression"}


def _parse_arithmetic(expr, unary_ops):
    """
    A simple recursive-descent parser for basic arithmetic and functions.
    Supports +, -, *, /, ^ with correct operator precedence.
    Handles parentheses, negative numbers, and scientific functions. No eval().
    """
    tokens = _tokenize(expr)
    pos = [0]  # mutable index

    def parse_expression():
        left = parse_term()
        while pos[0] < len(tokens) and tokens[pos[0]] in ('+', '-'):
            op = tokens[pos[0]]
            pos[0] += 1
            right = parse_term()
            if op == '+':
                left = np.add(left, right)
            else:
                left = np.subtract(left, right)
        return left

    def parse_term():
        left = parse_power()
        while pos[0] < len(tokens) and tokens[pos[0]] in ('*', '/'):
            op = tokens[pos[0]]
            pos[0] += 1
            right = parse_power()
            if op == '*':
                left = np.multiply(left, right)
            else:
                if right == 0:
                    raise ZeroDivisionError()
                left = np.divide(left, right)
        return left

    def parse_power():
        left = parse_factor()
        while pos[0] < len(tokens) and tokens[pos[0]] == '^':
            pos[0] += 1
            right = parse_factor()
            left = np.power(left, right)
        return left

    def parse_factor():
        # Handle unary minus
        if pos[0] < len(tokens) and tokens[pos[0]] == '-':
            pos[0] += 1
            return np.negative(parse_factor())
        # Handle unary plus
        if pos[0] < len(tokens) and tokens[pos[0]] == '+':
            pos[0] += 1
            return parse_factor()
            
        # Handle scientific functions e.g., sin(30)
        if pos[0] < len(tokens) and tokens[pos[0]] in unary_ops:
            func_name = tokens[pos[0]]
            pos[0] += 1
            if pos[0] < len(tokens) and tokens[pos[0]] == '(':
                pos[0] += 1
                val = parse_expression()
                if pos[0] < len(tokens) and tokens[pos[0]] == ')':
                    pos[0] += 1
                else:
                    raise ValueError(f"Missing closing parenthesis for {func_name}")
                return unary_ops[func_name](val)
            else:
                raise ValueError(f"Expected '(' after function {func_name}")

        # Handle parentheses
        if pos[0] < len(tokens) and tokens[pos[0]] == '(':
            pos[0] += 1
            result = parse_expression()
            if pos[0] < len(tokens) and tokens[pos[0]] == ')':
                pos[0] += 1
            else:
                raise ValueError("Missing closing parenthesis")
            return result
            
        # Handle numbers
        if pos[0] < len(tokens):
            try:
                val = float(tokens[pos[0]])
                pos[0] += 1
                return val
            except ValueError:
                raise ValueError(f"Unexpected token: {tokens[pos[0]]}")
        raise ValueError("Unexpected end of expression")

    result = parse_expression()
    if pos[0] != len(tokens):
        raise ValueError("Unexpected tokens remaining")
    return result


def _tokenize(expr):
    """Tokenize an arithmetic expression into numbers, operators, parens, and functions."""
    tokens = []
    i = 0
    expr = expr.replace(" ", "")
    while i < len(expr):
        if expr[i] in "0123456789.":
            j = i
            while j < len(expr) and expr[j] in "0123456789.":
                j += 1
            tokens.append(expr[i:j])
            i = j
        elif expr[i].isalpha():
            j = i
            while j < len(expr) and (expr[j].isalpha() or expr[j].isdigit()):
                j += 1
            tokens.append(expr[i:j])
            i = j
        elif expr[i] in "+-*/()^":
            tokens.append(expr[i])
            i += 1
        else:
            raise ValueError(f"Invalid character: {expr[i]}")
    return tokens



# ──────────────────────────────────────────────
# Flask routes
# ──────────────────────────────────────────────
@app.route("/")
def index():
    """Serve the full HTML/CSS/JS page."""
    return HTML


@app.route("/calculate", methods=["POST"])
def do_calculate():
    """Run calculation and append to history DataFrame."""
    global history_df
    data = request.get_json(force=True)
    expr = data.get("expression", "")
    value = data.get("value", None)

    result = calculate(expr, value)

    # If successful, append to history
    if "result" in result:
        res_val = result["result"]
        # Format the result nicely
        if isinstance(res_val, float) and res_val == int(res_val) and abs(res_val) < 1e15:
            res_display = str(int(res_val))
        else:
            res_display = f"{res_val:.10g}"

        new_row = pd.DataFrame([{
            "id": len(history_df) + 1,
            "expression": expr,
            "result": res_display,
            "timestamp": datetime.now().strftime("%H:%M:%S")
        }])
        history_df = pd.concat([history_df, new_row], ignore_index=True)
        return jsonify({"result": res_display})
    else:
        return jsonify(result)


@app.route("/history")
def get_history():
    """Return the DataFrame as JSON."""
    records = history_df.to_dict(orient="records")
    return jsonify(records)


@app.route("/clear", methods=["POST"])
def clear_history():
    """Reset the DataFrame."""
    global history_df
    history_df = pd.DataFrame(columns=["id", "expression", "result", "timestamp"])
    return jsonify({"status": "cleared"})


# ──────────────────────────────────────────────
# Embedded HTML / CSS / JS
# ──────────────────────────────────────────────
HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Scientific Calculator</title>
<meta name="description" content="A scientific calculator web app with history tracking, powered by NumPy.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500;600;700&family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<style>
/* ── Reset & Variables ────────────────────── */
*, *::before, *::after { margin:0; padding:0; box-sizing:border-box; }

:root {
  --bg-deep:       #0a0c10;
  --bg-panel:      #12151c;
  --bg-card:       #181c26;
  --bg-button:     #1e2333;
  --bg-button-hover: #272d40;
  --border:        #2a3040;
  --border-glow:   #3d4663;

  --text-primary:  #e8ecf4;
  --text-secondary:#8892a8;
  --text-dim:      #5a6378;

  --accent-blue:   #4facfe;
  --accent-cyan:   #00f2fe;
  --accent-purple: #a855f7;
  --accent-orange: #fb923c;
  --accent-green:  #34d399;
  --accent-red:    #f87171;
  --accent-pink:   #f472b6;

  --grad-display:  linear-gradient(135deg, #0f1219 0%, #151a25 100%);
  --grad-accent:   linear-gradient(135deg, var(--accent-blue), var(--accent-cyan));
  --grad-equals:   linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  --grad-sci:      linear-gradient(135deg, #a855f7 0%, #6366f1 100%);

  --radius:        12px;
  --radius-sm:     8px;
  --shadow-glow:   0 0 30px rgba(79, 172, 254, 0.08);
  --transition:    0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

body {
  font-family: 'Inter', -apple-system, sans-serif;
  background: var(--bg-deep);
  color: var(--text-primary);
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  overflow-x: hidden;
}

/* ── Background animated grid ─────────────── */
body::before {
  content: '';
  position: fixed; inset: 0;
  background-image:
    radial-gradient(circle at 25% 25%, rgba(79,172,254,0.03) 0%, transparent 50%),
    radial-gradient(circle at 75% 75%, rgba(168,85,247,0.03) 0%, transparent 50%);
  pointer-events: none;
  z-index: 0;
}

/* ── Header ───────────────────────────────── */
.header {
  width: 100%;
  padding: 20px 32px;
  display: flex;
  align-items: center;
  gap: 14px;
  z-index: 1;
  border-bottom: 1px solid var(--border);
  background: rgba(18, 21, 28, 0.8);
  backdrop-filter: blur(20px);
}

.header-icon {
  width: 38px; height: 38px;
  border-radius: 10px;
  background: var(--grad-accent);
  display: flex; align-items: center; justify-content: center;
  font-size: 18px;
  box-shadow: 0 0 20px rgba(79,172,254,0.25);
}

.header h1 {
  font-family: 'Inter', sans-serif;
  font-size: 18px;
  font-weight: 600;
  background: var(--grad-accent);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  letter-spacing: -0.02em;
}

.header-badge {
  font-size: 10px;
  padding: 3px 8px;
  border-radius: 6px;
  background: rgba(79,172,254,0.1);
  color: var(--accent-blue);
  font-weight: 600;
  letter-spacing: 0.05em;
}

/* ── Main Layout ──────────────────────────── */
.main {
  display: flex;
  gap: 24px;
  padding: 28px 32px;
  max-width: 1100px;
  width: 100%;
  z-index: 1;
  flex: 1;
}

/* ── Calculator Panel ─────────────────────── */
.calc-panel {
  flex: 0 0 55%;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* ── Display ──────────────────────────────── */
.display-wrapper {
  background: var(--grad-display);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 24px 28px;
  position: relative;
  overflow: hidden;
  box-shadow: var(--shadow-glow), inset 0 1px 0 rgba(255,255,255,0.03);
}

.display-wrapper::before {
  content: '';
  position: absolute; top: 0; left: 0; right: 0;
  height: 1px;
  background: var(--grad-accent);
  opacity: 0.4;
}

.display-expr {
  font-family: 'JetBrains Mono', monospace;
  font-size: 15px;
  color: var(--text-secondary);
  min-height: 24px;
  word-break: break-all;
  line-height: 1.5;
  transition: color var(--transition);
}

.display-result {
  font-family: 'JetBrains Mono', monospace;
  font-size: 40px;
  font-weight: 600;
  color: var(--text-primary);
  text-align: right;
  min-height: 52px;
  margin-top: 8px;
  word-break: break-all;
  line-height: 1.2;
  transition: color var(--transition);
}

.display-result.error {
  color: var(--accent-red);
  font-size: 18px;
}

/* ── Indicator dots ───────────────────────── */
.display-indicators {
  display: flex;
  gap: 6px;
  margin-top: 12px;
}

.indicator {
  width: 6px; height: 6px;
  border-radius: 50%;
  background: var(--text-dim);
  transition: background var(--transition);
}

.indicator.active { background: var(--accent-green); box-shadow: 0 0 8px rgba(52,211,153,0.4); }

/* ── Button grid ──────────────────────────── */
.btn-grid {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.btn-row {
  display: flex;
  gap: 8px;
}

.btn {
  flex: 1;
  font-family: 'JetBrains Mono', monospace;
  font-size: 14px;
  font-weight: 500;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--bg-button);
  color: var(--text-primary);
  cursor: pointer;
  padding: 16px 6px;
  transition: all var(--transition);
  user-select: none;
  position: relative;
  overflow: hidden;
  text-align: center;
}

.btn::after {
  content: '';
  position: absolute; inset: 0;
  background: radial-gradient(circle at center, rgba(255,255,255,0.06) 0%, transparent 70%);
  opacity: 0;
  transition: opacity var(--transition);
}

.btn:hover {
  background: var(--bg-button-hover);
  border-color: var(--border-glow);
  transform: translateY(-1px);
}
.btn:hover::after { opacity: 1; }

.btn:active {
  transform: translateY(0) scale(0.97);
}

/* Button colour groups */
.btn-sci {
  background: rgba(168, 85, 247, 0.08);
  color: var(--accent-purple);
  border-color: rgba(168, 85, 247, 0.15);
  font-size: 12px;
}
.btn-sci:hover {
  background: rgba(168, 85, 247, 0.15);
  border-color: rgba(168, 85, 247, 0.3);
}

.btn-op {
  background: rgba(79, 172, 254, 0.08);
  color: var(--accent-blue);
  border-color: rgba(79, 172, 254, 0.15);
  font-size: 18px;
}
.btn-op:hover {
  background: rgba(79, 172, 254, 0.15);
  border-color: rgba(79, 172, 254, 0.3);
}

.btn-num {
  font-size: 18px;
  font-weight: 600;
}

.btn-equals {
  background: var(--grad-equals);
  color: #0a0c10;
  border: none;
  font-size: 22px;
  font-weight: 700;
  box-shadow: 0 4px 15px rgba(79, 172, 254, 0.25);
}
.btn-equals:hover {
  box-shadow: 0 6px 25px rgba(79, 172, 254, 0.35);
  transform: translateY(-2px);
}

.btn-clear {
  background: rgba(248, 113, 113, 0.08);
  color: var(--accent-red);
  border-color: rgba(248, 113, 113, 0.15);
}
.btn-clear:hover {
  background: rgba(248, 113, 113, 0.15);
  border-color: rgba(248, 113, 113, 0.3);
}

.btn-action {
  background: rgba(251, 146, 60, 0.08);
  color: var(--accent-orange);
  border-color: rgba(251, 146, 60, 0.15);
}
.btn-action:hover {
  background: rgba(251, 146, 60, 0.15);
  border-color: rgba(251, 146, 60, 0.3);
}

/* ── History Panel ────────────────────────── */
.history-panel {
  flex: 0 0 42%;
  display: flex;
  flex-direction: column;
  background: var(--bg-panel);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
  box-shadow: var(--shadow-glow);
}

.history-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
  background: rgba(255,255,255,0.01);
}

.history-header h2 {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  letter-spacing: 0.06em;
  text-transform: uppercase;
  display: flex;
  align-items: center;
  gap: 8px;
}

.history-count {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
  background: rgba(79, 172, 254, 0.1);
  color: var(--accent-blue);
  font-weight: 600;
}

.btn-clear-hist {
  font-family: 'Inter', sans-serif;
  font-size: 11px;
  font-weight: 500;
  padding: 6px 12px;
  border-radius: 6px;
  border: 1px solid rgba(248, 113, 113, 0.2);
  background: rgba(248, 113, 113, 0.06);
  color: var(--accent-red);
  cursor: pointer;
  transition: all var(--transition);
  letter-spacing: 0.02em;
}
.btn-clear-hist:hover {
  background: rgba(248, 113, 113, 0.12);
  border-color: rgba(248, 113, 113, 0.35);
}

.history-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.history-list::-webkit-scrollbar { width: 4px; }
.history-list::-webkit-scrollbar-track { background: transparent; }
.history-list::-webkit-scrollbar-thumb { background: var(--border); border-radius: 4px; }

.history-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 200px;
  color: var(--text-dim);
  font-size: 13px;
  gap: 8px;
}

.history-empty-icon {
  font-size: 32px;
  opacity: 0.5;
}

.history-item {
  display: flex;
  align-items: center;
  padding: 12px 14px;
  border-radius: var(--radius-sm);
  border: 1px solid transparent;
  transition: all var(--transition);
  gap: 12px;
  cursor: pointer;
  animation: slideIn 0.25s ease-out;
}

@keyframes slideIn {
  from { opacity: 0; transform: translateY(-8px); }
  to   { opacity: 1; transform: translateY(0); }
}

.history-item:hover {
  background: rgba(79, 172, 254, 0.04);
  border-color: var(--border);
}

.history-item-num {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
  font-weight: 600;
  color: var(--text-dim);
  min-width: 22px;
  text-align: center;
}

.history-item-body {
  flex: 1;
  min-width: 0;
}

.history-item-expr {
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  color: var(--text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.history-item-result {
  font-family: 'JetBrains Mono', monospace;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin-top: 2px;
}

.history-item-time {
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
  color: var(--text-dim);
  white-space: nowrap;
}

/* ── Footer ───────────────────────────────── */
.footer {
  width: 100%;
  padding: 14px 32px;
  border-top: 1px solid var(--border);
  text-align: center;
  font-size: 11px;
  color: var(--text-dim);
  z-index: 1;
  background: rgba(18, 21, 28, 0.6);
  backdrop-filter: blur(10px);
}

.footer kbd {
  display: inline-block;
  padding: 2px 6px;
  border-radius: 4px;
  border: 1px solid var(--border);
  background: var(--bg-button);
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
  color: var(--text-secondary);
  margin: 0 2px;
}

/* ── Pulse animation for active calculation ── */
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50%      { opacity: 0.5; }
}
.calculating .display-result {
  animation: pulse 0.6s ease-in-out;
}
</style>
</head>
<body>

<!-- Header -->
<header class="header">
  <div class="header-icon">⚛</div>
  <h1>Scientific Calculator</h1>
  <span class="header-badge">v1.0</span>
</header>

<!-- Main -->
<main class="main">

  <!-- ── Calculator Panel ── -->
  <section class="calc-panel">

    <!-- Display -->
    <div class="display-wrapper" id="display-wrapper">
      <div class="display-expr" id="display-expr"></div>
      <div class="display-result" id="display-result">0</div>
      <div class="display-indicators">
        <div class="indicator active" id="ind-ready" title="Ready"></div>
        <div class="indicator" id="ind-deg" title="Degrees mode"></div>
        <div class="indicator" id="ind-hist" title="History"></div>
      </div>
    </div>

    <!-- Button grid -->
    <div class="btn-grid">

      <!-- Row 1: Scientific functions -->
      <div class="btn-row">
        <button class="btn btn-sci" id="btn-sin" onclick="appendFunc('sin')">sin</button>
        <button class="btn btn-sci" id="btn-cos" onclick="appendFunc('cos')">cos</button>
        <button class="btn btn-sci" id="btn-tan" onclick="appendFunc('tan')">tan</button>
        <button class="btn btn-sci" id="btn-log" onclick="appendFunc('log')">ln</button>
        <button class="btn btn-sci" id="btn-log10" onclick="appendFunc('log10')">log₁₀</button>
      </div>

      <!-- Row 2: More scientific -->
      <div class="btn-row">
        <button class="btn btn-sci" id="btn-sqrt" onclick="appendFunc('sqrt')">√</button>
        <button class="btn btn-sci" id="btn-exp" onclick="appendFunc('exp')">eˣ</button>
        <button class="btn btn-sci" id="btn-pow" onclick="appendOp('^')">xⁿ</button>
        <button class="btn btn-sci" id="btn-fact" onclick="appendFunc('factorial')">n!</button>
        <button class="btn btn-sci" id="btn-abs" onclick="appendFunc('abs')">|x|</button>
      </div>

      <!-- Row 3: Clear, parens, %, divide -->
      <div class="btn-row">
        <button class="btn btn-clear" id="btn-ac" onclick="clearAll()">AC</button>
        <button class="btn btn-action" id="btn-del" onclick="deleteLast()">⌫</button>
        <button class="btn btn-action" id="btn-lparen" onclick="appendChar('(')">(</button>
        <button class="btn btn-action" id="btn-rparen" onclick="appendChar(')')">)</button>
        <button class="btn btn-op" id="btn-div" onclick="appendOp('/')">÷</button>
      </div>

      <!-- Row 4: 7 8 9 × -->
      <div class="btn-row">
        <button class="btn btn-num" id="btn-7" onclick="appendChar('7')">7</button>
        <button class="btn btn-num" id="btn-8" onclick="appendChar('8')">8</button>
        <button class="btn btn-num" id="btn-9" onclick="appendChar('9')">9</button>
        <button class="btn btn-op" id="btn-mul" onclick="appendOp('*')" style="flex:2">×</button>
      </div>

      <!-- Row 5: 4 5 6 − -->
      <div class="btn-row">
        <button class="btn btn-num" id="btn-4" onclick="appendChar('4')">4</button>
        <button class="btn btn-num" id="btn-5" onclick="appendChar('5')">5</button>
        <button class="btn btn-num" id="btn-6" onclick="appendChar('6')">6</button>
        <button class="btn btn-op" id="btn-sub" onclick="appendOp('-')" style="flex:2">−</button>
      </div>

      <!-- Row 6: 1 2 3 + -->
      <div class="btn-row">
        <button class="btn btn-num" id="btn-1" onclick="appendChar('1')">1</button>
        <button class="btn btn-num" id="btn-2" onclick="appendChar('2')">2</button>
        <button class="btn btn-num" id="btn-3" onclick="appendChar('3')">3</button>
        <button class="btn btn-op" id="btn-add" onclick="appendOp('+')" style="flex:2">+</button>
      </div>

      <!-- Row 7: 0 . = -->
      <div class="btn-row">
        <button class="btn btn-num" id="btn-0" onclick="appendChar('0')" style="flex:2">0</button>
        <button class="btn btn-num" id="btn-dot" onclick="appendChar('.')">.</button>
        <button class="btn btn-equals" id="btn-equals" onclick="doCalculate()" style="flex:2">=</button>
      </div>

    </div>
  </section>

  <!-- ── History Panel ── -->
  <aside class="history-panel">
    <div class="history-header">
      <h2>
        History
        <span class="history-count" id="history-count">0</span>
      </h2>
      <button class="btn-clear-hist" id="btn-clear-history" onclick="clearHistory()">Clear All</button>
    </div>
    <div class="history-list" id="history-list">
      <div class="history-empty" id="history-empty">
        <div class="history-empty-icon">📐</div>
        <div>No calculations yet</div>
        <div style="font-size:11px; margin-top:2px;">Results will appear here</div>
      </div>
    </div>
  </aside>

</main>

<!-- Footer -->
<footer class="footer">
  <kbd>0-9</kbd> Numbers &nbsp;·&nbsp;
  <kbd>+ - * /</kbd> Operators &nbsp;·&nbsp;
  <kbd>Enter</kbd> Calculate &nbsp;·&nbsp;
  <kbd>Esc</kbd> Clear &nbsp;·&nbsp;
  <kbd>Backspace</kbd> Delete
</footer>

<script>
/* ══════════════════════════════════════════════
   Calculator State
   ══════════════════════════════════════════════ */
let expression = '';
let justCalculated = false;

const exprEl   = document.getElementById('display-expr');
const resultEl = document.getElementById('display-result');
const histList = document.getElementById('history-list');
const histEmpty = document.getElementById('history-empty');
const histCount = document.getElementById('history-count');
const indReady  = document.getElementById('ind-ready');
const indHist   = document.getElementById('ind-hist');

/* ── Update display ───────────────────────── */
function updateDisplay() {
  exprEl.textContent = expression || '';
  if (!expression) {
    resultEl.textContent = '0';
    resultEl.classList.remove('error');
  }
}

/* ── Append a character (digit, dot) ──────── */
function appendChar(ch) {
  if (justCalculated) {
    // If user types a digit after =, start fresh
    expression = '';
    resultEl.textContent = '0';
    resultEl.classList.remove('error');
    justCalculated = false;
  }
  expression += ch;
  updateDisplay();
}

/* ── Append an operator ───────────────────── */
function appendOp(op) {
  if (justCalculated) {
    // If user types an operator after =, continue from result
    const lastResult = resultEl.textContent;
    if (lastResult && !resultEl.classList.contains('error')) {
      expression = lastResult;
    }
    justCalculated = false;
  }
  expression += op;
  updateDisplay();
}

/* ── Append a function call ───────────────── */
function appendFunc(fname) {
  if (justCalculated) {
    expression = '';
    resultEl.textContent = '0';
    resultEl.classList.remove('error');
    justCalculated = false;
  }
  expression += fname + '(';
  updateDisplay();
}

/* ── Delete last character ────────────────── */
function deleteLast() {
  if (justCalculated) {
    justCalculated = false;
  }
  expression = expression.slice(0, -1);
  updateDisplay();
}

/* ── Clear all ────────────────────────────── */
function clearAll() {
  expression = '';
  justCalculated = false;
  resultEl.textContent = '0';
  resultEl.classList.remove('error');
  updateDisplay();
}

/* ── Run calculation ──────────────────────── */
async function doCalculate() {
  if (!expression.trim()) return;

  const wrapper = document.getElementById('display-wrapper');
  wrapper.classList.add('calculating');
  indReady.style.background = 'var(--accent-orange)';

  try {
    const res = await fetch('/calculate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ expression: expression })
    });
    const data = await res.json();

    if (data.error) {
      resultEl.textContent = data.error;
      resultEl.classList.add('error');
    } else {
      resultEl.textContent = data.result;
      resultEl.classList.remove('error');
    }

    justCalculated = true;
    refreshHistory();

  } catch (err) {
    resultEl.textContent = 'Error: Connection failed';
    resultEl.classList.add('error');
  } finally {
    wrapper.classList.remove('calculating');
    indReady.style.background = '';
  }
}

/* ── Refresh history list ─────────────────── */
async function refreshHistory() {
  try {
    const res = await fetch('/history');
    const data = await res.json();

    histCount.textContent = data.length;
    indHist.classList.toggle('active', data.length > 0);

    if (data.length === 0) {
      histList.innerHTML = `
        <div class="history-empty">
          <div class="history-empty-icon">📐</div>
          <div>No calculations yet</div>
          <div style="font-size:11px; margin-top:2px;">Results will appear here</div>
        </div>`;
      return;
    }

    let html = '';
    // Show most recent first
    for (let i = data.length - 1; i >= 0; i--) {
      const item = data[i];
      html += `
        <div class="history-item" onclick="useHistoryResult('${item.result.toString().replace(/'/g, "\\'")}')">
          <div class="history-item-num">#${item.id}</div>
          <div class="history-item-body">
            <div class="history-item-expr">${escapeHtml(item.expression)}</div>
            <div class="history-item-result">${escapeHtml(String(item.result))}</div>
          </div>
          <div class="history-item-time">${escapeHtml(item.timestamp)}</div>
        </div>`;
    }
    histList.innerHTML = html;

  } catch (err) {
    // silently fail
  }
}

/* ── Use a history result ─────────────────── */
function useHistoryResult(val) {
  expression = val;
  justCalculated = false;
  resultEl.textContent = val;
  resultEl.classList.remove('error');
  updateDisplay();
}

/* ── Clear history ────────────────────────── */
async function clearHistory() {
  try {
    await fetch('/clear', { method: 'POST' });
    refreshHistory();
  } catch (err) {
    // silently fail
  }
}

/* ── HTML escaping ────────────────────────── */
function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

/* ── Keyboard support ─────────────────────── */
document.addEventListener('keydown', function(e) {
  const key = e.key;

  // Prevent default for keys we handle
  if ('0123456789.+-*/^()'.includes(key) || key === 'Enter' || key === 'Escape' || key === 'Backspace') {
    e.preventDefault();
  }

  if ('0123456789.'.includes(key)) {
    appendChar(key);
  } else if ('+-'.includes(key)) {
    appendOp(key);
  } else if (key === '*') {
    appendOp('*');
  } else if (key === '/') {
    appendOp('/');
  } else if (key === '^') {
    appendOp('^');
  } else if (key === '(' || key === ')') {
    appendChar(key);
  } else if (key === 'Enter' || key === '=') {
    doCalculate();
  } else if (key === 'Escape') {
    clearAll();
  } else if (key === 'Backspace') {
    deleteLast();
  }
});

/* ── Initial history load ─────────────────── */
refreshHistory();
</script>

</body>
</html>
"""


# ──────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 50)
    print("  Scientific Calculator v1.0")
    print("  Open -> http://localhost:5000")
    print("=" * 50)
    # Auto-open browser after a short delay (so Flask has time to bind)
    threading.Timer(1.2, lambda: webbrowser.open("http://localhost:5000")).start()
    app.run(debug=True, port=5000)
