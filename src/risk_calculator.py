import csv
import math
import random
import tkinter as tk
from dataclasses import dataclass
from tkinter import filedialog, messagebox, ttk


APP_TITLE = "小升初派位风险测算器"
DEFAULT_ROWS = 6


@dataclass
class VolunteerRow:
    order: int
    school: str
    seats: float
    applicants: float
    preferred: bool
    conditional_prob: float
    reach_prob: float
    joint_prob: float


class RiskCalculator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("980x720")
        self.minsize(880, 620)

        self.entries = []
        self.result_rows = []
        self._build_style()
        self._build_ui()
        self._fill_example()

    def _build_style(self):
        self.style = ttk.Style(self)
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass
        self.style.configure("Title.TLabel", font=("Microsoft YaHei UI", 17, "bold"))
        self.style.configure("Sub.TLabel", font=("Microsoft YaHei UI", 10), foreground="#555555")
        self.style.configure("Header.TLabel", font=("Microsoft YaHei UI", 10, "bold"))
        self.style.configure("Result.TLabel", font=("Microsoft YaHei UI", 10))
        self.style.configure("Good.TLabel", font=("Microsoft YaHei UI", 10, "bold"), foreground="#126B3A")
        self.style.configure("Warn.TLabel", font=("Microsoft YaHei UI", 10, "bold"), foreground="#9A5A00")
        self.style.configure("Risk.TLabel", font=("Microsoft YaHei UI", 10, "bold"), foreground="#9B1C1C")

    def _build_ui(self):
        outer = ttk.Frame(self, padding=16)
        outer.pack(fill=tk.BOTH, expand=True)

        top = ttk.Frame(outer)
        top.pack(fill=tk.X)
        ttk.Label(top, text=APP_TITLE, style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(
            top,
            text="输入每个志愿的剩余名额和进入该志愿池的人数，测算条件概率与组合风险。结果仅供家长参考。",
            style="Sub.TLabel",
        ).pack(anchor=tk.W, pady=(4, 12))

        main = ttk.PanedWindow(outer, orient=tk.VERTICAL)
        main.pack(fill=tk.BOTH, expand=True)

        input_frame = ttk.LabelFrame(main, text="志愿数据")
        main.add(input_frame, weight=3)

        grid = ttk.Frame(input_frame, padding=10)
        grid.pack(fill=tk.BOTH, expand=True)

        headers = [
            ("志愿", 6),
            ("学校名称", 24),
            ("本轮剩余名额", 14),
            ("本轮候选人数", 14),
            ("愿意接受", 10),
        ]
        for col, (label, width) in enumerate(headers):
            ttk.Label(grid, text=label, style="Header.TLabel").grid(row=0, column=col, sticky="w", padx=4, pady=4)
            grid.columnconfigure(col, weight=1 if col == 1 else 0, minsize=width * 8)

        for idx in range(DEFAULT_ROWS):
            self._add_input_row(grid, idx)

        controls = ttk.Frame(input_frame, padding=(10, 0, 10, 10))
        controls.pack(fill=tk.X)
        ttk.Button(controls, text="计算", command=self.calculate).pack(side=tk.LEFT)
        ttk.Button(controls, text="清空", command=self.clear).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(controls, text="填入示例", command=self._fill_example).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Button(controls, text="导出CSV", command=self.export_csv).pack(side=tk.LEFT, padx=(8, 0))

        hint = ttk.Label(
            controls,
            text="提示：候选人数应包含你孩子所在的同一志愿池人数；如果不确定，可填估计值做情景比较。",
            style="Sub.TLabel",
        )
        hint.pack(side=tk.RIGHT)

        result_frame = ttk.LabelFrame(main, text="测算结果")
        main.add(result_frame, weight=4)

        columns = ("order", "school", "seats", "applicants", "p", "reach", "joint", "level")
        self.tree = ttk.Treeview(result_frame, columns=columns, show="headings", height=9)
        headings = {
            "order": "志愿",
            "school": "学校",
            "seats": "名额",
            "applicants": "候选人数",
            "p": "条件概率",
            "reach": "进入本轮概率",
            "joint": "本轮录取概率",
            "level": "风险提示",
        }
        widths = {
            "order": 56,
            "school": 190,
            "seats": 90,
            "applicants": 100,
            "p": 100,
            "reach": 110,
            "joint": 110,
            "level": 130,
        }
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], anchor=tk.CENTER if col != "school" else tk.W)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 6))

        summary_box = ttk.Frame(result_frame, padding=(10, 4, 10, 10))
        summary_box.pack(fill=tk.X)
        self.summary_var = tk.StringVar(value="点击“计算”查看组合结果。")
        ttk.Label(summary_box, textvariable=self.summary_var, style="Header.TLabel").pack(anchor=tk.W)
        self.detail_var = tk.StringVar(
            value="模型：p_r = min(1, 剩余名额 / 候选人数)；组合概率 = 1 - 连乘(1 - p_r)。"
        )
        ttk.Label(summary_box, textvariable=self.detail_var, style="Sub.TLabel", wraplength=920).pack(anchor=tk.W, pady=(4, 0))

        note = ttk.LabelFrame(outer, text="使用说明")
        note.pack(fill=tk.X, pady=(10, 0))
        note_text = (
            "1. 第一志愿通常可用“计划名额 / 第一志愿报名人数”近似。"
            "  2. 第二志愿以后要填“第一轮后剩余名额”和“流入该校的人数”。"
            "  3. 勾选“愿意接受”的学校会计入可接受录取概率；不勾选的学校用于提醒误填风险。"
            "  4. 这不是官方派位系统，只是概率估算器。"
        )
        ttk.Label(note, text=note_text, style="Sub.TLabel", wraplength=930, padding=8).pack(anchor=tk.W)

    def _add_input_row(self, parent, idx):
        order_var = tk.StringVar(value=str(idx + 1))
        school_var = tk.StringVar()
        seats_var = tk.StringVar()
        applicants_var = tk.StringVar()
        preferred_var = tk.BooleanVar(value=True)

        ttk.Label(parent, textvariable=order_var).grid(row=idx + 1, column=0, sticky="w", padx=4, pady=5)
        school = ttk.Entry(parent, textvariable=school_var)
        school.grid(row=idx + 1, column=1, sticky="ew", padx=4, pady=5)
        seats = ttk.Entry(parent, textvariable=seats_var, width=14)
        seats.grid(row=idx + 1, column=2, sticky="ew", padx=4, pady=5)
        applicants = ttk.Entry(parent, textvariable=applicants_var, width=14)
        applicants.grid(row=idx + 1, column=3, sticky="ew", padx=4, pady=5)
        preferred = ttk.Checkbutton(parent, variable=preferred_var)
        preferred.grid(row=idx + 1, column=4, sticky="w", padx=18, pady=5)

        self.entries.append(
            {
                "order": order_var,
                "school": school_var,
                "seats": seats_var,
                "applicants": applicants_var,
                "preferred": preferred_var,
            }
        )

    def _fill_example(self):
        example = [
            ("A中学", "100", "250", True),
            ("B中学", "30", "80", True),
            ("C中学", "50", "70", True),
            ("D中学", "80", "65", True),
            ("", "", "", True),
            ("", "", "", True),
        ]
        for row, values in zip(self.entries, example):
            school, seats, applicants, preferred = values
            row["school"].set(school)
            row["seats"].set(seats)
            row["applicants"].set(applicants)
            row["preferred"].set(preferred)
        self.calculate()

    def clear(self):
        for row in self.entries:
            row["school"].set("")
            row["seats"].set("")
            row["applicants"].set("")
            row["preferred"].set(True)
        self.result_rows = []
        self._refresh_tree([])
        self.summary_var.set("已清空。")
        self.detail_var.set("输入志愿数据后点击“计算”。")

    def _parse_float(self, value, label, order):
        text = value.strip()
        if not text:
            return None
        try:
            number = float(text)
        except ValueError as exc:
            raise ValueError(f"第 {order} 志愿的“{label}”不是数字。") from exc
        if number < 0:
            raise ValueError(f"第 {order} 志愿的“{label}”不能为负数。")
        return number

    def _collect_rows(self):
        rows = []
        for idx, entry in enumerate(self.entries, start=1):
            school = entry["school"].get().strip() or f"第{idx}志愿学校"
            seats_text = entry["seats"].get().strip()
            applicants_text = entry["applicants"].get().strip()
            if not seats_text and not applicants_text and not entry["school"].get().strip():
                continue
            seats = self._parse_float(seats_text, "剩余名额", idx)
            applicants = self._parse_float(applicants_text, "候选人数", idx)
            if seats is None or applicants is None:
                raise ValueError(f"第 {idx} 志愿请同时填写剩余名额和候选人数。")
            if applicants == 0:
                raise ValueError(f"第 {idx} 志愿候选人数不能为 0。")
            rows.append((idx, school, seats, applicants, entry["preferred"].get()))
        if not rows:
            raise ValueError("请至少填写一行志愿数据。")
        return rows

    def calculate(self):
        try:
            raw_rows = self._collect_rows()
        except ValueError as exc:
            messagebox.showerror("输入有误", str(exc))
            return

        reach_prob = 1.0
        result_rows = []
        acceptable_total = 0.0
        any_total = 0.0

        for order, school, seats, applicants, preferred in raw_rows:
            conditional = min(1.0, seats / applicants)
            joint = reach_prob * conditional
            any_total += joint
            if preferred:
                acceptable_total += joint
            result_rows.append(
                VolunteerRow(
                    order=order,
                    school=school,
                    seats=seats,
                    applicants=applicants,
                    preferred=preferred,
                    conditional_prob=conditional,
                    reach_prob=reach_prob,
                    joint_prob=joint,
                )
            )
            reach_prob *= (1.0 - conditional)

        unassigned = max(0.0, 1.0 - any_total)
        unacceptable = max(0.0, any_total - acceptable_total)
        self.result_rows = result_rows
        self._refresh_tree(result_rows)

        self.summary_var.set(
            f"可接受学校录取概率约 {self._pct(acceptable_total)}；"
            f"未落入已填志愿概率约 {self._pct(unassigned)}。"
        )
        self.detail_var.set(
            f"填报志愿内任一录取概率约 {self._pct(any_total)}。"
            f"其中不愿意接受但仍可能录取的概率约 {self._pct(unacceptable)}。"
            " 第二志愿及以后高度依赖真实流入人数，建议用乐观/中性/保守三组数字分别测算。"
        )

    def _refresh_tree(self, rows):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in rows:
            risk = self._risk_label(row.conditional_prob)
            school_name = row.school if row.preferred else f"{row.school}（不建议填）"
            self.tree.insert(
                "",
                tk.END,
                values=(
                    row.order,
                    school_name,
                    self._fmt_number(row.seats),
                    self._fmt_number(row.applicants),
                    self._pct(row.conditional_prob),
                    self._pct(row.reach_prob),
                    self._pct(row.joint_prob),
                    risk,
                ),
            )

    def export_csv(self):
        if not self.result_rows:
            self.calculate()
            if not self.result_rows:
                return
        path = filedialog.asksaveasfilename(
            title="导出测算结果",
            defaultextension=".csv",
            filetypes=[("CSV 文件", "*.csv")],
            initialfile="小升初派位风险测算结果.csv",
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["志愿", "学校", "剩余名额", "候选人数", "愿意接受", "条件概率", "进入本轮概率", "本轮录取概率"])
            for row in self.result_rows:
                writer.writerow(
                    [
                        row.order,
                        row.school,
                        self._fmt_number(row.seats),
                        self._fmt_number(row.applicants),
                        "是" if row.preferred else "否",
                        self._pct(row.conditional_prob),
                        self._pct(row.reach_prob),
                        self._pct(row.joint_prob),
                    ]
                )
        messagebox.showinfo("导出完成", f"已导出：\n{path}")

    @staticmethod
    def _pct(value):
        if math.isnan(value) or math.isinf(value):
            return "-"
        return f"{value * 100:.1f}%"

    @staticmethod
    def _fmt_number(value):
        if abs(value - round(value)) < 1e-9:
            return str(int(round(value)))
        return f"{value:.2f}"

    @staticmethod
    def _risk_label(p):
        if p >= 0.75:
            return "较稳"
        if p >= 0.40:
            return "中等"
        if p >= 0.20:
            return "偏冲"
        return "高风险"


if __name__ == "__main__":
    random.seed()
    app = RiskCalculator()
    app.mainloop()
