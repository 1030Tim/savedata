
import ast
import operator
import re
import tkinter as tk
from tkinter import ttk, messagebox


SAMPLE = """
int x = 1;
int i = 0;
int j = 0;

for (i = 0; i < 4; i++) 
{
    for (j = 0; j<4; j++)
    {
        x += j+i;
    }
}

if (x > 5) 
{
    x++;
}
else 
{
    x = 0;
}

while (i > 0) {
    i--;
}
"""


# ============================================================
# 1. C++ tokenizer：將程式碼切成 token
# ============================================================

TOKEN_RE = re.compile(
    r"//[^\n]*"
    r"|/\*[\s\S]*?\*/"
    r"|(?:\d+\.\d+|\d+)"
    r"|(?:[A-Za-z_]\w*)"
    r"|(?:\+\+|--|\+=|-=|\*=|/=|==|!=|<=|>=|&&|\|\|)"
    r"|[^\s]",
)


def tokenize(source):
    tokens = []
    for line_no, line in enumerate(source.splitlines(), 1):
        # 此 MVP 暫不支援字串、字元與預處理指令。
        for match in TOKEN_RE.finditer(line):
            token = match.group()
            if token.startswith("//"):
                break
            if token.startswith("/*"):
                raise SyntaxError(
                    f"第 {line_no} 行：目前請使用 // 單行註解"
                )
            tokens.append((token, line_no))
    tokens.append(("<EOF>", max(1, len(source.splitlines()))))
    return tokens


# ============================================================
# 2. Parser：將 token 轉成簡單的語法樹
# ============================================================

class Parser:
    def __init__(self, source):
        self.tokens = tokenize(source)
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos][0]

    def line(self):
        return self.tokens[self.pos][1]

    def take(self):
        token = self.tokens[self.pos][0]
        self.pos += 1
        return token

    def expect(self, expected):
        actual = self.take()
        if actual != expected:
            raise SyntaxError(
                f"第 {self.tokens[self.pos - 1][1]} 行："
                f"預期 {expected}，實際得到 {actual}"
            )

    def collect_until(self, delimiter):
        result = []
        depth = 0

        while self.peek() != "<EOF>":
            token = self.peek()

            if token == delimiter and depth == 0:
                break

            token = self.take()
            if token == "(":
                depth += 1
            elif token == ")":
                depth -= 1

            result.append(token)

        return result

    def parse(self):
        statements = []
        while self.peek() != "<EOF>":
            statements.append(self.statement())
        return statements

    def statement(self):
        line = self.line()
        token = self.peek()

        if token == "{":
            self.take()
            body = []
            while self.peek() not in ("}", "<EOF>"):
                body.append(self.statement())
            self.expect("}")
            return ("block", line, body)

        if token == "if":
            self.take()
            self.expect("(")
            cond = self.collect_until(")")
            self.expect(")")
            yes = self.statement()
            no = None
            if self.peek() == "else":
                self.take()
                no = self.statement()
            return ("if", line, cond, yes, no)

        if token == "while":
            self.take()
            self.expect("(")
            cond = self.collect_until(")")
            self.expect(")")
            body = self.statement()
            return ("while", line, cond, body)

        if token == "for":
            self.take()
            self.expect("(")
            init = self.collect_until(";")
            self.expect(";")
            cond = self.collect_until(";")
            self.expect(";")
            update = self.collect_until(")")
            self.expect(")")
            body = self.statement()
            return ("for", line, init, cond, update, body)

        # 暫時支援 int、long、short、double、float、bool
        if token in ("int", "long", "short", "double", "float", "bool"):
            type_name = self.take()
            declaration = self.collect_until(";")
            self.expect(";")
            return ("decl", line, type_name, declaration)

        if token == ";":
            self.take()
            return ("noop", line)

        expr = self.collect_until(";")
        self.expect(";")
        if not expr:
            return ("noop", line)

        return ("expr", line, expr)


# ============================================================
# 3. 安全的運算式 evaluator
#    不使用 eval()，只允許白名單中的運算
# ============================================================

BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

CMP_OPS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}

UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
    ast.Not: operator.not_,
}


def expression_text(tokens):
    text = " ".join(tokens)
    text = text.replace("&&", " and ")
    text = text.replace("||", " or ")
    text = re.sub(r"!(?!=)", " not ", text)
    text = re.sub(r"\btrue\b", "True", text)
    text = re.sub(r"\bfalse\b", "False", text)
    return text.strip()


def safe_eval(tokens, env):
    text = expression_text(tokens)
    if not text:
        return True

    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"不支援的運算式：{text}") from exc

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)

        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float, bool)):
                return node.value
            raise ValueError("不支援字串或其他常數")

        if isinstance(node, ast.Name):
            if node.id not in env:
                raise ValueError(f"變數尚未宣告：{node.id}")
            return env[node.id]

        if isinstance(node, ast.BinOp) and type(node.op) in BIN_OPS:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ValueError("MVP 限制：次方不可超過 10")
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
                raise ValueError("除數不可為 0")
            return BIN_OPS[type(node.op)](left, right)

        if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPS:
            return UNARY_OPS[type(node.op)](visit(node.operand))

        if isinstance(node, ast.BoolOp):
            values = [visit(v) for v in node.values]
            if isinstance(node.op, ast.And):
                return all(values)
            if isinstance(node.op, ast.Or):
                return any(values)

        if isinstance(node, ast.Compare):
            left = visit(node.left)
            for op, comparator in zip(node.ops, node.comparators):
                right = visit(comparator)
                fn = CMP_OPS.get(type(op))
                if fn is None or not fn(left, right):
                    return False
                left = right
            return True

        raise ValueError(
            f"不支援的運算式節點：{type(node).__name__}"
        )

    return visit(tree)


# ============================================================
# 4. 執行器：每個事件都保存當下狀態
# ============================================================

ASSIGN_RE = re.compile(
    r"^([A-Za-z_]\w*)\s*(\+=|-=|\*=|/=|=)\s*(.+)$"
)


class Interpreter:
    def __init__(self, source, max_steps=2000):
        self.source = source
        self.tree = Parser(source).parse()
        self.env = {}
        self.trace = []
        self.max_steps = max_steps
        self.steps = 0

    def record(self, line, description):
        self.steps += 1
        if self.steps > self.max_steps:
            raise RuntimeError(
                f"超過 {self.max_steps} 步，可能是無窮迴圈"
            )
        self.trace.append({
            "line": line,
            "description": description,
            "env": dict(self.env),
        })

    def execute(self):
        for node in self.tree:
            self.run(node)
        if not self.trace:
            self.record(1, "程式沒有可執行的語句")
        return self.trace

    def run(self, node):
        kind, line, *args = node

        if kind == "noop":
            return

        if kind == "block":
            for child in args[0]:
                self.run(child)
            return

        if kind == "decl":
            type_name, tokens = args
            if not tokens:
                return

            # 第一版只支援一個變數的宣告
            name = tokens[0]
            if not re.fullmatch(r"[A-Za-z_]\w*", name):
                raise ValueError(f"第 {line} 行：不支援的變數宣告")

            if name in self.env:
                raise ValueError(f"第 {line} 行：變數重複宣告 {name}")

            if len(tokens) >= 2 and tokens[1] == "=":
                value = safe_eval(tokens[2:], self.env)
            else:
                value = False if type_name == "bool" else 0

            if type_name in ("int", "long", "short"):
                value = int(value)
            elif type_name in ("float", "double"):
                value = float(value)
            elif type_name == "bool":
                value = bool(value)

            self.env[name] = value
            self.record(line, f"宣告 {name} = {value}")
            return

        if kind == "expr":
            self.run_expr(line, args[0])
            return

        if kind == "if":
            cond, yes, no = args
            result = bool(safe_eval(cond, self.env))
            self.record(line, f"if 條件 → {result}")
            self.run(yes if result else no) if (
                yes if result else no
            ) is not None else None
            return

        if kind == "while":
            cond, body = args
            while safe_eval(cond, self.env):
                self.record(line, "while 條件 → True")
                self.run(body)
            self.record(line, "while 條件 → False")
            return

        if kind == "for":
            init, cond, update, body = args

            if init:
                self.run_expr(line, init)

            # 空條件視為 true，並由 max_steps 保護
            while safe_eval(cond, self.env) if cond else True:
                self.record(line, "for 條件 → True")
                self.run(body)
                if update:
                    self.run_expr(line, update)

            self.record(line, "for 條件 → False")
            return

        raise ValueError(f"未知語句：{kind}")

    def run_expr(self, line, tokens):
        if not tokens:
            return

        # i++、++i、i--、--i
        if len(tokens) == 2 and tokens[0] in ("++", "--"):
            name, op = tokens[1], tokens[0]
            self.change_value(name, op, 1, line)
            return

        if len(tokens) == 2 and tokens[1] in ("++", "--"):
            name, op = tokens[0], tokens[1]
            self.change_value(name, op, 1, line)
            return

        match = ASSIGN_RE.match(" ".join(tokens))
        if match:
            name, op, rhs = match.groups()
            if name not in self.env:
                raise ValueError(f"第 {line} 行：變數尚未宣告 {name}")

            value = safe_eval(rhs.split(), self.env)

            if op == "=":
                self.env[name] = value
            else:
                fn = {
                    "+=": operator.add,
                    "-=": operator.sub,
                    "*=": operator.mul,
                    "/=": operator.truediv,
                }[op]
                if op == "/=" and value == 0:
                    raise ValueError("除數不可為 0")
                self.env[name] = fn(self.env[name], value)

            self.record(line, f"{name} {op} {rhs} → {self.env[name]}")
            return

        raise ValueError(
            f"第 {line} 行：目前不支援這個語句：{' '.join(tokens)}"
        )

    def change_value(self, name, op, amount, line):
        if name not in self.env:
            raise ValueError(f"第 {line} 行：變數尚未宣告 {name}")
        delta = amount if op == "++" else -amount
        self.env[name] += delta
        self.record(line, f"{name} {op} → {self.env[name]}")


# ============================================================
# 5. UI：原始碼 / 圖形 / 分段執行
# ============================================================

class VisualizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("C++ Visualizer MVP")
        self.root.geometry("1400x820")
        self.root.minsize(1050, 650)

        self.trace = []
        self.index = 0
        self.playing = False
        self.after_id = None

        self.build_ui()
        self.load_sample()

    def build_ui(self):
        toolbar = ttk.Frame(self.root, padding=8)
        toolbar.pack(fill="x")

        ttk.Button(
            toolbar, text="▶ 執行 / 產生步驟", command=self.run_code
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar, text="⏮ 上一步", command=self.previous
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar, text="下一步 ⏭", command=self.next_step
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar, text="自動播放", command=self.play
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar, text="暫停", command=self.pause
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar, text="重播", command=self.replay
        ).pack(side="left", padx=3)

        self.status = ttk.Label(toolbar, text="等待執行")
        self.status.pack(side="right", padx=8)

        panes = ttk.PanedWindow(self.root, orient="horizontal")
        panes.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # 區塊一：原始程式碼
        left = ttk.Frame(panes, padding=6)
        ttk.Label(left, text="① 原始程式碼（C++ 子集）").pack(anchor="w")

        self.editor = tk.Text(
            left, wrap="none", undo=True,
            font=("Menlo", 12), width=42
        )
        self.editor.pack(fill="both", expand=True, pady=(6, 0))
        self.editor.tag_configure(
            "current", background="#ffe08a", foreground="#202020"
        )

        # 區塊二：圖形化狀態
        middle = ttk.Frame(panes, padding=6)
        ttk.Label(middle, text="② 變數圖形化").pack(anchor="w")

        self.canvas = tk.Canvas(
            middle, background="#f5f7fa", highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True, pady=(6, 0))

        # 區塊三：逐步執行
        right = ttk.Frame(panes, padding=6)
        ttk.Label(right, text="③ 執行紀錄").pack(anchor="w")

        self.step_label = ttk.Label(right, text="尚未執行")
        self.step_label.pack(anchor="w", pady=(6, 4))

        self.log = tk.Listbox(right, font=("Menlo", 10), width=34)
        self.log.pack(fill="both", expand=True)

        panes.add(left, weight=4)
        panes.add(middle, weight=4)
        panes.add(right, weight=3)

    def load_sample(self):
        self.editor.insert("1.0", SAMPLE)

    def run_code(self):
        self.pause()
        try:
            source = self.editor.get("1.0", "end-1c")
            interpreter = Interpreter(source)
            self.trace = interpreter.execute()
            self.index = 0

            self.log.delete(0, "end")
            for i, event in enumerate(self.trace):
                self.log.insert(
                    "end",
                    f"{i + 1:03d} | L{event['line']} | "
                    f"{event['description']}"
                )

            self.show_step()
        except Exception as exc:
            messagebox.showerror("程式執行錯誤", str(exc))
            self.status.config(text="執行失敗")

    def show_step(self):
        if not self.trace:
            return

        event = self.trace[self.index]
        self.status.config(
            text=f"步驟 {self.index + 1} / {len(self.trace)}"
        )
        self.step_label.config(
            text=f"第 {event['line']} 行：{event['description']}"
        )

        self.editor.tag_remove("current", "1.0", "end")
        self.editor.tag_add(
            "current",
            f"{event['line']}.0",
            f"{event['line']}.end"
        )
        self.editor.see(f"{event['line']}.0")

        self.log.selection_clear(0, "end")
        self.log.selection_set(self.index)
        self.log.see(self.index)

        self.draw_variables(event["env"])

    def draw_variables(self, env):
        self.canvas.delete("all")
        self.canvas.update_idletasks()
        width = max(250, self.canvas.winfo_width())

        if not env:
            self.canvas.create_text(
                width / 2, 60,
                text="目前沒有變數",
                font=("Menlo", 14)
            )
            return

        self.canvas.create_text(
            20, 20, anchor="w",
            text="Memory / Variables",
            font=("Menlo", 12, "bold")
        )

        columns = max(1, int(width // 180))
        for i, (name, value) in enumerate(env.items()):
            col = i % columns
            row = i // columns
            x = 20 + col * 180
            y = 45 + row * 100

            self.canvas.create_rectangle(
                x, y, x + 150, y + 72,
                fill="#dcecff", outline="#3975b7", width=2
            )
            self.canvas.create_text(
                x + 75, y + 20, text=name,
                font=("Menlo", 12, "bold")
            )
            self.canvas.create_text(
                x + 75, y + 49, text=str(value),
                font=("Menlo", 16)
            )

    def next_step(self):
        self.pause()
        if self.trace and self.index < len(self.trace) - 1:
            self.index += 1
            self.show_step()

    def previous(self):
        self.pause()
        if self.trace and self.index > 0:
            self.index -= 1
            self.show_step()

    def play(self):
        if not self.trace:
            self.run_code()
        if not self.trace:
            return
        self.playing = True
        self.tick()

    def tick(self):
        if not self.playing:
            return
        if self.index >= len(self.trace) - 1:
            self.pause()
            return
        self.index += 1
        self.show_step()
        self.after_id = self.root.after(700, self.tick)

    def pause(self):
        self.playing = False
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def replay(self):
        self.pause()
        if self.trace:
            self.index = 0
            self.show_step()


if __name__ == "__main__":
    root = tk.Tk()
    app = VisualizerApp(root)
    root.mainloop()
