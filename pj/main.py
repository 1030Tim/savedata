"""C++ Visualizer - Arithmetic Animation & Clean Pink Theme"""
import os
import re
import shutil
import subprocess
import tempfile
import tkinter as tk
from tkinter import messagebox
from pathlib import Path

# 粉色系主題配色 (Dark Pink Theme)
BG, PANEL, PANEL2 = "#1d1824", "#262030", "#342c42"
FG, MUTED, PINK, PASTEL_PINK, PURPLE, GREEN, YELLOW = "#fae8ff", "#b19dc9", "#ff79c6", "#ffb3d1", "#bd93f9", "#50fa7b", "#f1fa8c"

DEFAULT_CODE = r"""
#include <iostream>
using namespace std;

int main() {
    int x = 1;
    int i = 0;
    for (i = 0; i < 4; i++) {
        x += 2;
    }
    if (x > 5) {
        x++;
    } else {
        x = 0;
    }
    cout << "x = " << x << endl;
    return 0;
}
"""

CALLBACK = r"""
import lldb, os
def trace_stop(frame, bp_loc, internal_dict):
    entry = frame.GetLineEntry()
    if not entry.IsValid():
        return False
    if (entry.GetFileSpec().GetFilename() or "") != "main.cpp":
        return False
    print("__STEP_BEGIN__")
    print("LINE:", entry.GetLine())
    f = frame.GetThread().GetFrameAtIndex(0)
    for v in f.GetVariables(True, True, True, True):
        name = v.GetName() or ""
        typ = v.GetTypeName() or ""
        typ = typ.replace("std::__cxx11::", "").replace("std::", "")
        val = (v.GetValue() or "").replace("\n", "\\n")
        print("VAR:", name, "|", typ, "|", val)
    print("__STEP_END__")
    return False
def __lldb_init_module(debugger, internal_dict):
    target = debugger.GetSelectedTarget()
    path = os.environ.get("CPPV_SOURCE_PATH", "")
    try:
        with open(path, encoding="utf-8") as f:
            count = len(f.readlines())
    except Exception:
        count = 500
    for line in range(1, count + 1):
        bp = target.BreakpointCreateByLocation(path, line)
        if bp.IsValid() and bp.GetNumLocations():
            bp.SetScriptCallbackFunction("cppv_trace.trace_stop")
"""

class App:
    def __init__(self, root):
        self.root = root
        root.title("C++ Visualizer - Arithmetic Animation")
        root.geometry("1650x840")
        root.minsize(1200, 650)
        root.configure(bg=BG)
        self.trace, self.index, self.playing, self.after_id = [], 0, False, None
        self.tempdir = None
        
        # 紀錄上一個步驟的變數狀態，用來比對並做出「相加動畫」效果
        self.prev_vars = {}
        
        self.build()
        self.editor.insert("1.0", DEFAULT_CODE)
        root.protocol("WM_DELETE_WINDOW", self.close)

    def button(self, parent, text, command):
        return tk.Button(parent, text=text, command=command, bg=PANEL2, fg=PINK,
                         activebackground="#4a3b5c", activeforeground=PASTEL_PINK,
                         relief="flat", bd=0, padx=10, pady=6, cursor="hand2",
                         font=("Menlo", 10, "bold"))

    def title(self, parent, text):
        tk.Label(parent, text=text, bg=PANEL, fg=PINK,
                 font=("Menlo", 11, "bold")).pack(anchor="w")

    def build(self):
        bar = tk.Frame(self.root, bg=BG, padx=10, pady=8)
        bar.pack(fill="x")
        tk.Label(bar, text="💕 C++ VISUALIZER", bg=BG, fg=PINK,
                 font=("Menlo", 13, "bold")).pack(side="left", padx=(0, 14))
        for text, fn in [
            ("▶ 編譯並追蹤", self.run_code), ("◀ 上一步", self.previous),
            ("下一步 ▶", self.next_step), ("自動播放", self.play),
            ("暫停", self.pause), ("重播", self.replay)
        ]:
            self.button(bar, text, fn).pack(side="left", padx=3)
        self.status = tk.Label(bar, text="等待執行", bg=BG, fg=MUTED, font=("Menlo", 10))
        self.status.pack(side="right", padx=8)

        split = tk.PanedWindow(self.root, orient="horizontal", bg=BG,
                               sashwidth=6, bd=0, sashrelief="flat")
        split.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        left = tk.Frame(split, bg=PANEL, padx=8, pady=8)
        mid1 = tk.Frame(split, bg=PANEL, padx=8, pady=8)
        mid2 = tk.Frame(split, bg=PANEL, padx=8, pady=8)
        right = tk.Frame(split, bg=PANEL, padx=8, pady=8)
        
        split.add(left, minsize=260, width=380)
        split.add(mid1, minsize=240, width=350)
        split.add(mid2, minsize=260, width=420)
        split.add(right, minsize=240, width=320)

        # ① 原始程式碼
        self.title(left, "① 原始程式碼")
        ef = tk.Frame(left, bg=PANEL)
        ef.pack(fill="both", expand=True, pady=(8, 0))
        self.editor = tk.Text(ef, wrap="none", undo=True, bg=BG, fg=FG,
                              insertbackground=PINK, selectbackground="#5a3d58",
                              relief="flat", font=("Menlo", 11), padx=9, pady=9)
        sy = tk.Scrollbar(ef, orient="vertical", command=self.editor.yview)
        sx = tk.Scrollbar(left, orient="horizontal", command=self.editor.xview)
        self.editor.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.editor.pack(side="left", fill="both", expand=True)
        sy.pack(side="right", fill="y")
        sx.pack(fill="x")
        self.editor.tag_configure("current", background="#4a2c40", foreground="#ffb3d1")

        # ② 變數狀態卡片
        self.title(mid1, "② 變數即時數值")
        self.canvas_vars = tk.Canvas(mid1, bg=BG, highlightthickness=0)
        self.canvas_vars.pack(fill="both", expand=True, pady=(8, 6))
        tk.Label(mid1, text="顯示變數當前數值。",
                 bg=PANEL, fg=MUTED, font=("Menlo", 9)).pack(anchor="w")

        # ③ 算術運算動態動畫區塊 (看到相加過程)
        self.title(mid2, "③ 數值相加與運算動畫")
        self.canvas_code_anim = tk.Canvas(mid2, bg=BG, highlightthickness=0)
        self.canvas_code_anim.pack(fill="both", expand=True, pady=(8, 6))
        tk.Label(mid2, text="肉眼直擊數值變動與加總過程。",
                 bg=PANEL, fg=MUTED, font=("Menlo", 9)).pack(anchor="w")

        # ④ 執行紀錄
        self.title(right, "④ 執行紀錄")
        self.step_label = tk.Label(right, text="尚未執行", bg=PANEL, fg=FG,
                                   justify="left", anchor="w", wraplength=300, font=("Menlo", 10))
        self.step_label.pack(fill="x", pady=(8, 6))
        self.log = tk.Listbox(right, bg=BG, fg=FG, selectbackground="#5a3d58",
                              highlightthickness=0, relief="flat", font=("Menlo", 9))
        self.log.pack(fill="both", expand=True)
        self.log.bind("<<ListboxSelect>>", self.select_step)

    def compiler(self):
        return shutil.which("clang++") or shutil.which("g++")

    def run_code(self):
        self.pause()
        compiler, lldb = self.compiler(), shutil.which("lldb")
        if not compiler:
            messagebox.showerror("缺少編譯器", "請安裝 clang++ 或 g++。")
            return
        if not lldb:
            messagebox.showerror("缺少 LLDB", "請安裝 LLDB。")
            return
        self.status.config(text="編譯與追蹤中…")
        self.root.update_idletasks()
        try:
            if self.tempdir:
                shutil.rmtree(self.tempdir, ignore_errors=True)
            self.tempdir = tempfile.mkdtemp(prefix="cpp_visualizer_")
            src = os.path.join(self.tempdir, "main.cpp")
            exe = os.path.join(self.tempdir, "program")
            cb = os.path.join(self.tempdir, "cppv_trace.py")
            Path(src).write_text(self.editor.get("1.0", "end-1c"), encoding="utf-8")
            Path(cb).write_text(CALLBACK, encoding="utf-8")
            built = subprocess.run(
                [compiler, "-std=c++20", "-g", "-O0", "-fno-omit-frame-pointer",
                 src, "-o", exe], capture_output=True, text=True, timeout=45)
            if built.returncode:
                self.status.config(text="編譯失敗")
                messagebox.showerror("C++ 編譯錯誤", (built.stderr or built.stdout)[-8000:])
                return
            env = os.environ.copy()
            env["CPPV_SOURCE_PATH"] = src
            env["PYTHONPATH"] = self.tempdir + os.pathsep + env.get("PYTHONPATH", "")
            proc = subprocess.run(
                [lldb, "--batch", "-o", f"target create {exe}",
                 "-o", f"command script import {cb}", "-o", "run"],
                cwd=self.tempdir, env=env, capture_output=True, text=True, timeout=60)
            self.trace = self.parse_trace(proc.stdout + "\n" + proc.stderr)
            if not self.trace:
                self.status.config(text="未取得快照")
                messagebox.showwarning("沒有取得變數快照", "編譯成功，但沒有回傳變數。")
                return
            self.index = 0
            self.prev_vars = {}
            self.log.delete(0, "end")
            for n, ev in enumerate(self.trace, 1):
                self.log.insert("end", f"{n:03d} | Line {ev['line']}")
            self.show_step()
            self.status.config(text=f"追蹤完成：{len(self.trace)} 個快照")
        except subprocess.TimeoutExpired:
            self.status.config(text="逾時")
            messagebox.showerror("執行逾時", "程式可能有無窮迴圈。")
        except Exception as exc:
            self.status.config(text="追蹤失敗")
            messagebox.showerror("執行錯誤", str(exc))

    def parse_trace(self, output):
        events, current = [], None
        for raw in output.splitlines():
            s = raw.strip()
            if s == "__STEP_BEGIN__":
                current = {"line": 1, "vars": {}}
            elif s == "__STEP_END__":
                if current is not None:
                    events.append(current)
                current = None
            elif current is not None and s.startswith("LINE:"):
                try:
                    current["line"] = int(s.split(":", 1)[1].strip())
                except ValueError:
                    pass
            elif current is not None and s.startswith("VAR:"):
                parts = s[4:].strip().split("|", 2)
                if len(parts) >= 3 and parts[0].strip():
                    current["vars"][parts[0].strip()] = {
                        "type": parts[1].strip(), "value": parts[2].strip()}
        compact = []
        for ev in events:
            sig = (ev["line"], tuple((k, v["value"]) for k, v in ev["vars"].items()))
            if not compact or sig != (compact[-1]["line"], tuple((k, v["value"]) for k, v in compact[-1]["vars"].items())):
                compact.append(ev)
        return compact

    def show_step(self):
        if not self.trace:
            return
        ev = self.trace[self.index]
        self.status.config(text=f"步驟 {self.index + 1} / {len(self.trace)}")
        self.step_label.config(text=f"快照 {self.index + 1} / {len(self.trace)}\n正在執行第 {ev['line']} 行")
        self.editor.tag_remove("current", "1.0", "end")
        self.editor.tag_add("current", f"{ev['line']}.0", f"{ev['line']}.end")
        self.editor.see(f"{ev['line']}.0")
        self.log.selection_clear(0, "end")
        if self.index < self.log.size():
            self.log.selection_set(self.index)
            self.log.see(self.index)
            
        code_lines = self.editor.get("1.0", "end-1c").splitlines()
        current_code_text = code_lines[ev['line'] - 1].strip() if 0 <= ev['line'] - 1 < len(code_lines) else ""

        # 繪製各區塊
        self.draw_clean_vars(ev["vars"])
        self.draw_arithmetic_animation(ev['line'], current_code_text, ev["vars"])
        
        # 更新上一步狀態
        self.prev_vars = {k: v["value"] for k, v in ev["vars"].items()}

    def draw_clean_vars(self, variables):
        c = self.canvas_vars
        c.delete("all")
        c.update_idletasks()
        width, height = max(220, c.winfo_width()), max(220, c.winfo_height())
        c.create_text(16, 15, anchor="w", text="VARIABLES", fill=MUTED, font=("Menlo", 9, "bold"))
        
        if not variables:
            c.create_text(width / 2, 70, text="無變數", fill=MUTED, font=("Menlo", 11))
            return

        box_w, box_h, gx, gy = 150, 65, 12, 12
        cols = max(1, (width - 20) // (box_w + gx))
        
        for i, (name, v) in enumerate(variables.items()):
            row, col = divmod(i, cols)
            x, y = 12 + col * (box_w + gx), 38 + row * (box_h + gy)
            if y + box_h > height - 5: break
            
            c.create_rectangle(x, y, x + box_w, y + box_h, fill=PANEL2, outline=PINK, width=1.5)
            c.create_text(x + 10, y + 18, anchor="w", text=f"{name}", fill=PASTEL_PINK, font=("Menlo", 10, "bold"))
            c.create_text(x + 10, y + 43, anchor="w", text=f"= {v['value']}", fill=GREEN, font=("Menlo", 12, "bold"))

    def draw_arithmetic_animation(self, line_num, code_text, variables):
        c = self.canvas_code_anim
        c.delete("all")
        c.update_idletasks()
        width, height = max(260, c.winfo_width()), max(220, c.winfo_height())
        
        c.create_text(16, 15, anchor="w", text="ARITHMETIC ANIMATION", fill=MUTED, font=("Menlo", 9, "bold"))
        
        # 顯示目前執行的程式碼行
        y = 40
        c.create_rectangle(12, y, width - 12, y + 55, fill="#4a2c40", outline=PINK, width=2)
        c.create_text(20, y + 18, anchor="w", text=f"Line {line_num}: {code_text[:30]}", fill=YELLOW, font=("Menlo", 10, "bold"))
        
        y_state = y + 70
        c.create_text(16, y_state, anchor="w", text="數值變動與加總動畫：", fill=MUTED, font=("Menlo", 9))
        
        y_state += 20
        for name, v in variables.items():
            if y_state > height - 15: break
            curr_val = v["value"]
            prev_val = self.prev_vars.get(name, curr_val)
            
            # 判斷是否有發生數值變化（如相加、累加）
            changed = (prev_val != curr_val)
            
            c.create_rectangle(12, y_state, width - 12, y_state + 38, fill=PANEL2, outline=PINK if changed else "#5a3d58", width=2 if changed else 1)
            
            if changed:
                # 顯示具體的運算過程動畫：舊值 ➔ 新值
                anim_text = f"{name}: {prev_val} ➔ {curr_val} (已更新!)"
                text_color = GREEN
            else:
                anim_text = f"{name} = {curr_val}"
                text_color = FG
                
            c.create_text(20, y_state + 19, anchor="w", text=anim_text, fill=text_color, font=("Menlo", 10, "bold"))
            y_state += 46

    def select_step(self, _event=None):
        selection = self.log.curselection()
        if selection:
            self.pause()
            self.index = selection[0]
            self.show_step()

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
        if not self.trace: self.run_code()
        if self.trace:
            self.playing = True
            self.tick()

    def tick(self):
        if not self.playing: return
        if self.index >= len(self.trace) - 1:
            self.pause()
            return
        self.index += 1
        self.show_step()
        self.after_id = self.root.after(650, self.tick)

    def pause(self):
        self.playing = False
        if self.after_id is not None:
            try: self.root.after_cancel(self.after_id)
            except tk.TclError: pass
            self.after_id = None

    def replay(self):
        self.pause()
        if self.trace:
            self.index = 0
            self.show_step()

    def close(self):
        self.pause()
        if self.tempdir: shutil.rmtree(self.tempdir, ignore_errors=True)
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
