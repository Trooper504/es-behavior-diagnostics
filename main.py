# main.py
# Графический интерфейс пользователя (GUI) реляционной экспертной системы
# диагностики причин аномального информационного поведения пользователей в КИС.

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from inference_engine import InferenceEngine
from knowledge_base import (
    METADATA,
    TRANSITION_TABLE,
    QUESTIONS_ANSWERS,
    PRODUCTION_RULES_LIST,
)


RISK_STYLES = {
    "Норма":       {"card_bg": "#edf7ed", "badge_bg": "#1b5e20", "title_fg": "#1b5e20"},
    "Низкий":      {"card_bg": "#ebf8ff", "badge_bg": "#2b6cb0", "title_fg": "#1e4e8c"},
    "Средний":     {"card_bg": "#fff8e6", "badge_bg": "#b7791f", "title_fg": "#975a16"},
    "Высокий":     {"card_bg": "#fff5eb", "badge_bg": "#c05621", "title_fg": "#9c4221"},
    "Критический": {"card_bg": "#fff5f5", "badge_bg": "#c53030", "title_fg": "#9b2c2c"},
}


class ExpertSystemApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Экспертная система — Диагностика аномального поведения в КИС (v2.0)")
        self.root.geometry("820x620")
        self.root.minsize(740, 560)
        self.root.configure(bg="#eef2f6")

        self.engine = InferenceEngine()
        self.selected_answer = tk.StringVar(value="")

        self._build_layout()
        self.render_state()

    def _build_layout(self):
        """Создает постоянную структуру главного окна приложения."""
        # --- 1. Шапка приложения ---
        header_frame = tk.Frame(self.root, bg="#1f3a5f", padx=22, pady=14)
        header_frame.pack(fill="x")

        tk.Label(
            header_frame,
            text="Экспертная система диагностики аномального поведения",
            font=("Segoe UI", 14, "bold"),
            fg="#ffffff",
            bg="#1f3a5f",
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            header_frame,
            text="Предметная область: КИС, «теневые ИТ» (Shadow IT / Shadow AI), UEBA и Process Mining",
            font=("Segoe UI", 9),
            fg="#cbd8e6",
            bg="#1f3a5f",
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        # --- 2. Панель Таблицы 3 («Текущее состояние») ---
        state_bar = tk.Frame(self.root, bg="#dce6f2", padx=22, pady=8)
        state_bar.pack(fill="x")

        self.state_label = tk.Label(
            state_bar,
            text="",
            font=("Segoe UI", 10, "bold"),
            fg="#102a43",
            bg="#dce6f2",
        )
        self.state_label.pack(side="left")

        self.status_label = tk.Label(
            state_bar,
            text="",
            font=("Segoe UI", 10),
            fg="#334e68",
            bg="#dce6f2",
        )
        self.status_label.pack(side="right")

        # --- 3. Основная карточка диалога / заключения ---
        self.main_card = tk.Frame(
            self.root,
            bg="#ffffff",
            bd=1,
            relief="solid",
            padx=26,
            pady=20,
        )
        self.main_card.pack(fill="both", expand=True, padx=22, pady=16)

        self.prev_answer_label = tk.Label(
            self.main_card,
            text="",
            font=("Segoe UI", 9, "italic"),
            fg="#52606d",
            bg="#ffffff",
            anchor="w",
            justify="left",
        )
        self.prev_answer_label.pack(fill="x", pady=(0, 8))

        # Строка заголовка карточки + индикатор уровня риска (на финальном экране)
        title_row = tk.Frame(self.main_card, bg="#ffffff")
        title_row.pack(fill="x")
        self.title_row = title_row

        self.prompt_title_label = tk.Label(
            title_row,
            text="",
            font=("Segoe UI", 10, "bold"),
            fg="#1f3a5f",
            bg="#ffffff",
            anchor="w",
        )
        self.prompt_title_label.pack(side="left")

        self.risk_badge_label = tk.Label(
            title_row,
            text="",
            font=("Segoe UI", 9, "bold"),
            fg="#ffffff",
            bg="#1b5e20",
            padx=10,
            pady=3,
        )

        self.prompt_text_label = tk.Label(
            self.main_card,
            text="",
            font=("Segoe UI", 12),
            fg="#102a43",
            bg="#ffffff",
            anchor="w",
            justify="left",
            wraplength=710,
        )
        self.prompt_text_label.pack(fill="x", pady=(8, 14))

        # Контейнер вариантов ответа или карточки деталей решения
        self.content_frame = tk.Frame(self.main_card, bg="#ffffff")
        self.content_frame.pack(fill="both", expand=True)

        # Панель навигации внутри карточки («Назад», «Далее», «Сохранить отчет»)
        self.card_actions = tk.Frame(self.main_card, bg="#ffffff")
        self.card_actions.pack(fill="x", pady=(12, 0))

        self.back_button = tk.Button(
            self.card_actions,
            text="←  Назад",
            font=("Segoe UI", 10),
            bg="#e2e8f0",
            fg="#1a202c",
            activebackground="#cbd5e0",
            relief="flat",
            padx=16,
            pady=7,
            cursor="hand2",
            command=self.on_back_click,
        )

        self.next_button = tk.Button(
            self.card_actions,
            text="Далее  →",
            font=("Segoe UI", 10, "bold"),
            bg="#2b6cb0",
            fg="#ffffff",
            activebackground="#1e4e8c",
            activeforeground="#ffffff",
            relief="flat",
            padx=22,
            pady=7,
            cursor="hand2",
            command=self.on_next_click,
        )

        self.export_button = tk.Button(
            self.card_actions,
            text="Сохранить отчет (.txt / .html)",
            font=("Segoe UI", 10, "bold"),
            bg="#2f855a",
            fg="#ffffff",
            activebackground="#22543d",
            activeforeground="#ffffff",
            relief="flat",
            padx=18,
            pady=7,
            cursor="hand2",
            command=self.on_export_click,
        )

        # --- 4. Нижняя панель с обязательными кнопками управления ---
        bottom_bar = tk.Frame(self.root, bg="#e2e8f0", padx=22, pady=12)
        bottom_bar.pack(fill="x", side="bottom")

        self.help_button = tk.Button(
            bottom_bar,
            text="? Помощь (Объяснение)",
            font=("Segoe UI", 10, "bold"),
            bg="#0f766e",
            fg="#ffffff",
            activebackground="#115e59",
            activeforeground="#ffffff",
            relief="flat",
            padx=16,
            pady=6,
            cursor="hand2",
            command=self.on_help_click,
        )
        self.help_button.pack(side="left")

        self.kb_button = tk.Button(
            bottom_bar,
            text="База знаний",
            font=("Segoe UI", 10),
            bg="#334e68",
            fg="#ffffff",
            activebackground="#243b53",
            activeforeground="#ffffff",
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
            command=self.on_kb_viewer_click,
        )
        self.kb_button.pack(side="left", padx=(10, 0))

        self.exit_button = tk.Button(
            bottom_bar,
            text="Выход",
            font=("Segoe UI", 10),
            bg="#c53030",
            fg="#ffffff",
            activebackground="#9b2c2c",
            activeforeground="#ffffff",
            relief="flat",
            padx=18,
            pady=6,
            cursor="hand2",
            command=self.on_exit_click,
        )
        self.exit_button.pack(side="right", padx=(10, 0))

        self.restart_button = tk.Button(
            bottom_bar,
            text="Начать сначала",
            font=("Segoe UI", 10),
            bg="#4a5568",
            fg="#ffffff",
            activebackground="#2d3748",
            activeforeground="#ffffff",
            relief="flat",
            padx=16,
            pady=6,
            cursor="hand2",
            command=self.on_restart_click,
        )
        self.restart_button.pack(side="right")

    def _set_card_background(self, bg_color: str):
        for widget in (
            self.main_card,
            self.prev_answer_label,
            self.title_row,
            self.prompt_title_label,
            self.prompt_text_label,
            self.content_frame,
            self.card_actions,
        ):
            widget.config(bg=bg_color)

    def render_state(self):
        """Отрисовывает текущее состояние решателя из Таблицы 3."""
        node = self.engine.get_current_node()
        state_num = self.engine.current_state
        end_flag = self.engine.end_of_search
        step_num = len(self.engine.history) + 1

        self.state_label.config(
            text=f"Таблица 3 — Текущее состояние: {state_num}  |  Шаг диалога: {step_num}"
        )
        self.status_label.config(
            text=f"Конец поиска: {end_flag} ({'решение найдено' if end_flag == 1 else 'идет опрос'})"
        )

        if self.engine.last_answer:
            self.prev_answer_label.config(text=f"Предыдущий ответ: {self.engine.last_answer}")
        else:
            self.prev_answer_label.config(text="Начало сеанса диагностики (выберите подходящий вариант)")

        for widget in self.content_frame.winfo_children():
            widget.destroy()
        self.selected_answer.set("")

        # Сброс кнопок внутри карточки
        self.back_button.pack_forget()
        self.next_button.pack_forget()
        self.export_button.pack_forget()
        self.risk_badge_label.pack_forget()

        if self.engine.can_step_back():
            self.back_button.pack(side="left")

        if self.engine.is_finished():
            risk = node["risk_level"]
            style = RISK_STYLES.get(risk, RISK_STYLES["Средний"])
            card_bg = style["card_bg"]

            self._set_card_background(card_bg)
            self.prompt_title_label.config(
                text="РЕШЕНИЕ ЭКСПЕРТНОЙ СИСТЕМЫ:",
                fg=style["title_fg"],
            )
            self.risk_badge_label.config(
                text=f"Уровень риска: {risk}",
                bg=style["badge_bg"],
            )
            self.risk_badge_label.pack(side="right")

            self.prompt_text_label.config(
                text=node["diagnosis"],
                font=("Segoe UI", 13, "bold"),
            )

            rule = self.engine.get_fired_rule()
            details = [
                ("Описание вывода:", node["text"]),
                ("Ответственное подразделение:", node["responsible_unit"]),
                ("Нормативный контекст:", node["normative_ref"]),
                ("Рекомендуемые меры:", node["recommendation"]),
                ("Сработавшее правило:", f"{rule['id']} — {rule['formula']}" if rule else "Не определено"),
            ]

            for label_text, val_text in details:
                row = tk.Frame(self.content_frame, bg=card_bg)
                row.pack(fill="x", pady=3)
                tk.Label(
                    row,
                    text=label_text,
                    font=("Segoe UI", 9, "bold"),
                    fg="#334e68",
                    bg=card_bg,
                    anchor="w",
                ).pack(fill="x")
                tk.Label(
                    row,
                    text=val_text,
                    font=("Segoe UI", 10),
                    fg="#102a43",
                    bg=card_bg,
                    anchor="w",
                    justify="left",
                    wraplength=700,
                ).pack(fill="x", padx=(10, 0))

            self.export_button.pack(side="right")
        else:
            self._set_card_background("#ffffff")
            self.prompt_title_label.config(
                text="ВОПРОС ЭКСПЕРТНОЙ СИСТЕМЫ:",
                fg="#1f3a5f",
            )
            self.prompt_text_label.config(
                text=node["text"],
                font=("Segoe UI", 12),
            )

            for ans in self.engine.get_available_answers():
                rb = tk.Radiobutton(
                    self.content_frame,
                    text=ans,
                    variable=self.selected_answer,
                    value=ans,
                    tristatevalue="__none__",
                    font=("Segoe UI", 11),
                    bg="#ffffff",
                    activebackground="#edf2f7",
                    fg="#102a43",
                    selectcolor="#ffffff",
                    anchor="w",
                    justify="left",
                    wraplength=670,
                    padx=8,
                    pady=6,
                    cursor="hand2",
                )
                rb.pack(fill="x", pady=3)

            self.next_button.pack(side="right")

    def on_next_click(self):
        choice = self.selected_answer.get()
        if not choice:
            messagebox.showwarning(
                "Ответ не выбран",
                "Пожалуйста, выберите один из вариантов ответа перед продолжением.",
            )
            return
        self.engine.submit_answer(choice)
        self.render_state()

    def on_back_click(self):
        if self.engine.step_back():
            self.render_state()

    def on_restart_click(self):
        self.engine.reset()
        self.render_state()

    def on_exit_click(self):
        self.root.destroy()

    def on_export_click(self):
        """Сохраняет протокол диагностики в формате TXT или HTML."""
        if not self.engine.is_finished():
            return

        default_name = f"protocol_state_{self.engine.current_state}.html"
        filepath = filedialog.asksaveasfilename(
            title="Сохранить протокол диагностики",
            initialfile=default_name,
            defaultextension=".html",
            filetypes=[
                ("HTML-отчет (*.html)", "*.html"),
                ("Текстовый протокол (*.txt)", "*.txt"),
            ],
        )
        if not filepath:
            return

        try:
            content = (
                self.engine.generate_protocol_html()
                if filepath.lower().endswith(".html")
                else self.engine.generate_protocol_text()
            )
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            messagebox.showinfo(
                "Отчет сохранен",
                f"Протокол диагностики успешно сохранен:\n{filepath}",
            )
        except OSError as exc:
            messagebox.showerror("Ошибка сохранения", f"Не удалось записать файл:\n{exc}")

    def on_help_click(self):
        """Открывает модальное окно Блока объяснений (Таблица 4) с режимами ПОЧЕМУ?/КАК? и Canvas."""
        data = self.engine.get_explanation_data()
        mode = data["mode"]

        help_win = tk.Toplevel(self.root)
        help_win.title("? Помощь — Блок объяснений (Таблица 4)")
        help_win.geometry("820x620")
        help_win.minsize(720, 520)
        help_win.configure(bg="#f4f6f9")
        help_win.transient(self.root)
        help_win.grab_set()

        # Цветовая кодировка шапки по режиму работы Блока объяснений
        if mode == "why":
            header_bg = "#1f3a5f"
            header_title = "Режим «ПОЧЕМУ?» — обоснование текущего вопроса"
        elif data["state"] == 5:
            header_bg = "#1b5e20"
            header_title = "Режим «КАК?» — обоснование полученного решения (Норма)"
        else:
            header_bg = "#9c4221"
            header_title = "Режим «КАК?» — обоснование полученного диагноза"

        header = tk.Frame(help_win, bg=header_bg, padx=20, pady=12)
        header.pack(fill="x")

        tk.Label(
            header,
            text=header_title,
            font=("Segoe UI", 12, "bold"),
            fg="#ffffff",
            bg=header_bg,
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            header,
            text=(
                f"Таблица 3 — Текущее состояние: {data['state']}  |  "
                f"Конец поиска: {data['end_of_search']}  |  Источник: Таблица 4 «Объяснения»"
            ),
            font=("Segoe UI", 9),
            fg="#e2e8f0",
            bg=header_bg,
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        # --- Визуальная схема маршрута логического вывода (Canvas + горизонтальная прокрутка) ---
        canvas_card = tk.Frame(help_win, bg="#ffffff", bd=1, relief="solid", padx=12, pady=10)
        canvas_card.pack(fill="x", padx=18, pady=(14, 10))

        tk.Label(
            canvas_card,
            text="Визуальная схема маршрута логического вывода:",
            font=("Segoe UI", 9, "bold"),
            fg="#1f3a5f",
            bg="#ffffff",
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        canvas_wrap = tk.Frame(canvas_card, bg="#ffffff")
        canvas_wrap.pack(fill="x")

        route_canvas = tk.Canvas(canvas_wrap, height=118, bg="#ffffff", highlightthickness=0)
        h_scroll = tk.Scrollbar(canvas_wrap, orient="horizontal", command=route_canvas.xview)
        route_canvas.configure(xscrollcommand=h_scroll.set)
        route_canvas.pack(fill="x", expand=True)

        self._draw_route_diagram(route_canvas, data["path_nodes"])
        # Показываем полосу прокрутки только если схема шире окна
        total_w = int(route_canvas.cget("scrollregion").split()[2])
        if total_w > 750:
            h_scroll.pack(fill="x")

        # --- Текстовая область объяснения ---
        text_card = tk.Frame(help_win, bg="#ffffff", bd=1, relief="solid")
        text_card.pack(fill="both", expand=True, padx=18, pady=(0, 12))

        y_scroll = tk.Scrollbar(text_card, orient="vertical")
        text_box = tk.Text(
            text_card,
            wrap="word",
            font=("Segoe UI", 10),
            bg="#ffffff",
            fg="#102a43",
            relief="flat",
            padx=16,
            pady=12,
            yscrollcommand=y_scroll.set,
        )
        y_scroll.config(command=text_box.yview)
        y_scroll.pack(side="right", fill="y")
        text_box.pack(side="left", fill="both", expand=True)

        text_box.tag_configure("heading", font=("Segoe UI", 11, "bold"), foreground="#102a43")
        text_box.tag_configure("subhead", font=("Segoe UI", 10, "bold"), foreground="#1f3a5f")
        text_box.tag_configure("rule_box", font=("Segoe UI", 10, "bold"), background="#fefcbf", foreground="#744210")
        text_box.tag_configure("muted", font=("Segoe UI", 9, "italic"), foreground="#52606d")

        text_box.insert("end", f"{data['title']}\n", "heading")
        text_box.insert("end", f"{data['explanation']}\n\n")

        text_box.insert("end", "Подробности и критерии:\n", "subhead")
        text_box.insert("end", f"{data['details']}\n\n")

        if data["fired_rule"]:
            rule = data["fired_rule"]
            text_box.insert("end", f"Сработавшее продукционное правило ({rule['id']}):\n", "subhead")
            text_box.insert("end", f" {rule['formula']} \n\n", "rule_box")

        if data["history"]:
            text_box.insert("end", "Цепочка собранных фактов (история диалога):\n", "subhead")
            for step_i, (st_id, q_text, ans_text, _) in enumerate(data["history"], start=1):
                text_box.insert("end", f"  {step_i}. [Состояние {st_id}] {q_text}  →  {ans_text}\n")
        else:
            text_box.insert("end", "История диалога: пока не выбрано ни одного ответа (начальный вопрос).\n", "muted")

        text_box.config(state="disabled")

        tk.Button(
            help_win,
            text="Закрыть",
            font=("Segoe UI", 10, "bold"),
            bg="#2b6cb0",
            fg="#ffffff",
            activebackground="#1e4e8c",
            activeforeground="#ffffff",
            relief="flat",
            padx=22,
            pady=6,
            cursor="hand2",
            command=help_win.destroy,
        ).pack(pady=(0, 14))

    def _draw_route_diagram(self, canvas: tk.Canvas, path_nodes: list):
        """Отрисовывает пройденный маршрут логического вывода на холсте Canvas."""
        box_w = 104
        box_h = 54
        gap = 46
        pad_x = 24
        y_top = 34

        total_w = max(750, pad_x * 2 + len(path_nodes) * box_w + max(0, len(path_nodes) - 1) * gap)
        start_x = (total_w - (len(path_nodes) * box_w + max(0, len(path_nodes) - 1) * gap)) // 2

        for idx, item in enumerate(path_nodes):
            x1 = start_x + idx * (box_w + gap)
            y1 = y_top
            x2 = x1 + box_w
            y2 = y1 + box_h
            is_last = idx == len(path_nodes) - 1

            ntype = item["node_type"]
            if ntype == "start":
                fill, outline = "#edf2f7", "#718096"
            elif ntype == "question":
                fill, outline = "#ebf8ff", "#2b6cb0"
            elif item["state"] == 5:
                fill, outline = "#e6fffa", "#2f855a"
            else:
                fill, outline = "#fefcbf", "#b7791f"

            border_w = 2.6 if is_last else 1.2
            canvas.create_rectangle(x1, y1, x2, y2, fill=fill, outline=outline, width=border_w)

            label_text = f"[{item['state']}]\n{item['short_label']}"
            canvas.create_text(
                (x1 + x2) / 2,
                (y1 + y2) / 2,
                text=label_text,
                font=("Segoe UI", 8, "bold" if is_last else "normal"),
                fill="#102a43",
                justify="center",
            )

            if idx > 0:
                prev_x2 = x1 - gap
                mid_y = (y1 + y2) / 2
                canvas.create_line(
                    prev_x2, mid_y, x1, mid_y,
                    arrow=tk.LAST, width=1.6, fill="#4a5568"
                )
                edge_text = item["incoming_edge"] or ""
                # Чередуем подписи сверху и снизу от стрелки, чтобы избежать наложения
                text_y = y1 - 12 if idx % 2 == 1 else y2 + 14
                canvas.create_text(
                    (prev_x2 + x1) / 2,
                    text_y,
                    text=edge_text,
                    font=("Segoe UI", 8),
                    fill="#334e68",
                )

        canvas.configure(scrollregion=(0, 0, total_w, 118))

    def on_kb_viewer_click(self):
        """Открывает просмотрщик внешней базы знаний (Правила, Переходы, Состояния)."""
        win = tk.Toplevel(self.root)
        win.title("База знаний ЭС (knowledge_base.json)")
        win.geometry("880x540")
        win.configure(bg="#ffffff")
        win.transient(self.root)

        tk.Label(
            win,
            text=(
                f"{METADATA['system_name']} — "
                f"Состояний: {len(QUESTIONS_ANSWERS)}, Переходов: {len(TRANSITION_TABLE)}, "
                f"Правил: {len(PRODUCTION_RULES_LIST)}"
            ),
            font=("Segoe UI", 10, "bold"),
            fg="#ffffff",
            bg="#1f3a5f",
            padx=14,
            pady=10,
            anchor="w",
        ).pack(fill="x")

        notebook = ttk.Notebook(win)
        notebook.pack(fill="both", expand=True, padx=12, pady=12)

        # Вкладка 1: Продукционные правила
        tab_rules = tk.Frame(notebook, bg="#ffffff")
        notebook.add(tab_rules, text=f"Продукционные правила ({len(PRODUCTION_RULES_LIST)})")
        rules_tree = ttk.Treeview(
            tab_rules,
            columns=("id", "state", "formula"),
            show="headings",
        )
        rules_tree.heading("id", text="Правило")
        rules_tree.heading("state", text="Узел")
        rules_tree.heading("formula", text="Логическая формула («ЕСЛИ — ТО»)")
        rules_tree.column("id", width=95, anchor="center")
        rules_tree.column("state", width=65, anchor="center")
        rules_tree.column("formula", width=670, anchor="w")
        for r in PRODUCTION_RULES_LIST:
            rules_tree.insert("", "end", values=(r["id"], r["target_state"], r["formula"]))
        rules_tree.pack(fill="both", expand=True)

        # Вкладка 2: Таблица 1 — Переходы состояний
        tab_trans = tk.Frame(notebook, bg="#ffffff")
        notebook.add(tab_trans, text=f"Таблица 1: Переходы ({len(TRANSITION_TABLE)})")
        trans_tree = ttk.Treeview(
            tab_trans,
            columns=("s", "e", "flag", "ans"),
            show="headings",
        )
        trans_tree.heading("s", text="Нач. сост.")
        trans_tree.heading("e", text="Кон. сост.")
        trans_tree.heading("flag", text="Конец поиска")
        trans_tree.heading("ans", text="Ответ пользователя")
        trans_tree.column("s", width=90, anchor="center")
        trans_tree.column("e", width=90, anchor="center")
        trans_tree.column("flag", width=110, anchor="center")
        trans_tree.column("ans", width=540, anchor="w")
        for row in TRANSITION_TABLE:
            trans_tree.insert(
                "", "end",
                values=(row["start_state"], row["end_state"], row["end_of_search"], row["answer"]),
            )
        trans_tree.pack(fill="both", expand=True)

        # Вкладка 3: Таблица 2 — Состояния и решения
        tab_nodes = tk.Frame(notebook, bg="#ffffff")
        notebook.add(tab_nodes, text=f"Таблица 2: Узлы ({len(QUESTIONS_ANSWERS)})")
        nodes_tree = ttk.Treeview(
            tab_nodes,
            columns=("id", "type", "risk", "text"),
            show="headings",
        )
        nodes_tree.heading("id", text="Узел")
        nodes_tree.heading("type", text="Тип")
        nodes_tree.heading("risk", text="Риск")
        nodes_tree.heading("text", text="Текст вопроса / диагноза")
        nodes_tree.column("id", width=60, anchor="center")
        nodes_tree.column("type", width=85, anchor="center")
        nodes_tree.column("risk", width=110, anchor="center")
        nodes_tree.column("text", width=575, anchor="w")
        for state_id in sorted(QUESTIONS_ANSWERS.keys()):
            node = QUESTIONS_ANSWERS[state_id]
            nodes_tree.insert(
                "", "end",
                values=(state_id, node["type"], node.get("risk_level", "—"), node["text"]),
            )
        nodes_tree.pack(fill="both", expand=True)


if __name__ == "__main__":
    root = tk.Tk()
    app = ExpertSystemApp(root)
    root.mainloop()
