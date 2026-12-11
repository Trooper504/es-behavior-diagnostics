# inference_engine.py
# Машина вывода (Решатель) и Блок объяснений реляционной экспертной системы.
# Реализует прямой логический вывод по Таблице 1 (переходы), Таблице 2 (вопросы-ответы),
# Таблице 3 (управляющая ячейка «Текущее состояние») и Таблице 4 («Объяснения»).

from datetime import datetime
import html

from knowledge_base import (
    METADATA,
    TRANSITION_TABLE,
    QUESTIONS_ANSWERS,
    EXPLANATIONS,
    PRODUCTION_RULES_LIST,
    PRODUCTION_RULES_BY_PATH,
)


class InferenceEngine:
    def __init__(self):
        # Таблица 3: управляющая ячейка «Текущее состояние»
        self.current_state = 0
        self.end_of_search = 0
        self.last_answer = None
        # Цепочка шагов: список кортежей (state_id, question_text, user_answer, short_answer)
        self.history = []
        self.session_started_at = None
        self.reset()

    def reset(self):
        """Сбрасывает Таблицу 3 в состояние 0 и выполняет автоматический стартовый переход (0 -> 1)."""
        self.current_state = 0
        self.end_of_search = 0
        self.last_answer = None
        self.history = []
        self.session_started_at = datetime.now()

        for row in TRANSITION_TABLE:
            if row["start_state"] == 0:
                self.current_state = row["end_state"]
                self.end_of_search = row["end_of_search"]
                break

    def get_current_node(self) -> dict:
        """Возвращает запись из Таблицы 2 («Вопросы-Ответы») для текущего состояния."""
        return QUESTIONS_ANSWERS[self.current_state]

    def get_available_answers(self) -> list:
        """Возвращает список допустимых ответов из Таблицы 1 для текущего состояния."""
        if self.end_of_search == 1:
            return []
        return [
            row["answer"]
            for row in TRANSITION_TABLE
            if row["start_state"] == self.current_state
        ]

    def submit_answer(self, user_answer: str) -> dict:
        """
        Обрабатывает ответ пользователя:
        1. Находит переход в Таблице 1 по паре (Текущее состояние, Ответ).
        2. Фиксирует шаг в истории диалога.
        3. Обновляет управляющую ячейку Таблицы 3 и флаг «Конец поиска».
        """
        if self.end_of_search == 1:
            return self.get_current_node()

        for row in TRANSITION_TABLE:
            if row["start_state"] == self.current_state and row["answer"] == user_answer:
                question_text = QUESTIONS_ANSWERS[self.current_state]["text"]
                short_ans = row.get("short_answer", user_answer)
                self.history.append((self.current_state, question_text, user_answer, short_ans))
                self.last_answer = user_answer
                self.current_state = row["end_state"]
                self.end_of_search = row["end_of_search"]
                return self.get_current_node()

        raise ValueError(
            f"Недопустимый ответ '{user_answer}' для состояния {self.current_state}."
        )

    def can_step_back(self) -> bool:
        """Проверяет возможность возврата на предыдущий шаг диалога."""
        return len(self.history) > 0

    def step_back(self) -> bool:
        """Возвращает решатель на один шаг назад по истории диалога."""
        if not self.history:
            return False

        prev_state, _, _, _ = self.history.pop()
        self.current_state = prev_state
        self.end_of_search = 0
        self.last_answer = self.history[-1][2] if self.history else None
        return True

    def is_finished(self) -> bool:
        """Возвращает True, если достигнут конечный узел (Конец поиска == 1)."""
        return self.end_of_search == 1

    def get_fired_rule(self) -> dict | None:
        """
        Определяет точное сработавшее продукционное правило по полной цепочке ответов.
        Обеспечивает однозначное разграничение пересекающихся маршрутов (например, состояния 7 и 8).
        """
        if not self.is_finished():
            return None
        answer_tuple = tuple(item[2] for item in self.history)
        return PRODUCTION_RULES_BY_PATH.get(answer_tuple)

    def get_path_nodes(self) -> list:
        """
        Формирует упорядоченную последовательность пройденных узлов от [0] до текущего состояния
        с подписями ребер для визуализации на холсте tkinter.Canvas.
        """
        nodes = [
            {
                "state": 0,
                "short_label": QUESTIONS_ANSWERS[0]["short_label"],
                "node_type": QUESTIONS_ANSWERS[0]["type"],
                "incoming_edge": None,
            }
        ]

        if not self.history:
            curr_node = QUESTIONS_ANSWERS[self.current_state]
            nodes.append(
                {
                    "state": self.current_state,
                    "short_label": curr_node["short_label"],
                    "node_type": curr_node["type"],
                    "incoming_edge": "Старт",
                }
            )
            return nodes

        first_state = self.history[0][0]
        nodes.append(
            {
                "state": first_state,
                "short_label": QUESTIONS_ANSWERS[first_state]["short_label"],
                "node_type": QUESTIONS_ANSWERS[first_state]["type"],
                "incoming_edge": "Старт",
            }
        )

        for idx, (_, _, _, short_ans) in enumerate(self.history):
            next_state = (
                self.history[idx + 1][0]
                if idx + 1 < len(self.history)
                else self.current_state
            )
            nxt_node = QUESTIONS_ANSWERS[next_state]
            nodes.append(
                {
                    "state": next_state,
                    "short_label": nxt_node["short_label"],
                    "node_type": nxt_node["type"],
                    "incoming_edge": short_ans,
                }
            )

        return nodes

    def get_explanation_data(self) -> dict:
        """
        Собирает полный пакет данных для Блока объяснений (Таблица 4):
        режим («why» / «how»), текст обоснования, сработавшее правило,
        историю фактов и узлы маршрута вывода.
        """
        exp = EXPLANATIONS[self.current_state]
        return {
            "state": self.current_state,
            "end_of_search": self.end_of_search,
            "mode": exp["mode"],
            "title": exp["title"],
            "explanation": exp["explanation"],
            "details": exp["details"],
            "fired_rule": self.get_fired_rule(),
            "history": list(self.history),
            "path_nodes": self.get_path_nodes(),
            "current_node": self.get_current_node(),
        }

    def generate_protocol_text(self, analyst_note: str = "") -> str:
        """Генерирует структурированный текстовый протокол диагностики (.txt)."""
        if not self.is_finished():
            raise RuntimeError("Невозможно сформировать протокол до завершения диагностики.")

        node = self.get_current_node()
        rule = self.get_fired_rule()
        exp = EXPLANATIONS[self.current_state]
        now_str = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        route_str = " -> ".join(f"[{n['state']}]" for n in self.get_path_nodes())

        lines = [
            "=" * 78,
            "ПРОТОКОЛ ДИАГНОСТИКИ АНОМАЛЬНОГО ИНФОРМАЦИОННОГО ПОВЕДЕНИЯ В КИС",
            "=" * 78,
            f"Система:                 {METADATA['system_name']}",
            f"Версия:                  {METADATA['version']}",
            f"Дата и время протокола:  {now_str}",
            f"Конечное состояние (Т3): {self.current_state}",
            f"Маршрут логического вывода: {route_str}",
            "-" * 78,
            "1. ИТОГОВОЕ ЗАКЛЮЧЕНИЕ",
            f"   Диагноз:              {node['diagnosis']}",
            f"   Уровень риска:        {node['risk_level']}",
            f"   Ответственный:        {node['responsible_unit']}",
            f"   Нормативный контекст: {node['normative_ref']}",
            "",
            "2. РЕКОМЕНДУЕМЫЕ МЕРЫ",
            f"   {node['recommendation']}",
            "",
            "3. ОБОСНОВАНИЕ ВЫВОДА (БЛОК ОБЪЯСНЕНИЙ, ТАБЛИЦА 4)",
            f"   Сработавшее правило:  {rule['id'] if rule else 'Не определено'}",
            f"   Формула правила:      {rule['formula'] if rule else '-'}",
            f"   Пояснение:            {exp['explanation']}",
            "",
            "4. ЦЕПОЧКА СОБРАННЫХ ФАКТОВ (ИСТОРИЯ ДИАЛОГА)",
        ]

        for idx, (st_id, q_text, ans_text, _) in enumerate(self.history, start=1):
            lines.append(f"   {idx}. [Состояние {st_id}] {q_text}")
            lines.append(f"      Ответ: {ans_text}")

        if analyst_note.strip():
            lines.extend(["", "5. ПРИМЕЧАНИЕ АНАЛИТИКА", f"   {analyst_note.strip()}"])

        lines.append("=" * 78)
        return "\n".join(lines)

    def generate_protocol_html(self, analyst_note: str = "") -> str:
        """Генерирует наглядный HTML-отчет по итогам сеанса диагностики (.html)."""
        if not self.is_finished():
            raise RuntimeError("Невозможно сформировать HTML-отчет до завершения диагностики.")

        node = self.get_current_node()
        rule = self.get_fired_rule()
        exp = EXPLANATIONS[self.current_state]
        now_str = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        route_str = " → ".join(f"[{n['state']}] {n['short_label']}" for n in self.get_path_nodes())

        risk_colors = {
            "Норма": "#1b5e20",
            "Низкий": "#2b6cb0",
            "Средний": "#b7791f",
            "Высокий": "#c05621",
            "Критический": "#c53030",
        }
        badge_color = risk_colors.get(node["risk_level"], "#334e68")

        history_rows = []
        for idx, (st_id, q_text, ans_text, _) in enumerate(self.history, start=1):
            history_rows.append(
                f"<tr><td>{idx}</td><td>Состояние {st_id}</td>"
                f"<td>{html.escape(q_text)}</td><td><strong>{html.escape(ans_text)}</strong></td></tr>"
            )

        note_block = ""
        if analyst_note.strip():
            note_block = (
                f"<h2>5. Примечание аналитика</h2>"
                f"<p>{html.escape(analyst_note.strip())}</p>"
            )

        return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>Протокол диагностики ЭС — Состояние {self.current_state}</title>
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #102a43; max-width: 880px; margin: 28px auto; padding: 0 20px; line-height: 1.5; }}
  .header {{ background: #1f3a5f; color: #ffffff; padding: 20px 24px; border-radius: 6px; }}
  .header h1 {{ margin: 0 0 6px 0; font-size: 20px; }}
  .meta {{ font-size: 13px; opacity: 0.9; }}
  .badge {{ display: inline-block; padding: 4px 12px; border-radius: 4px; color: #ffffff; font-weight: bold; background: {badge_color}; }}
  .card {{ background: #f8fafc; border: 1px solid #d9e2ec; border-radius: 6px; padding: 16px 20px; margin: 16px 0; }}
  .rule {{ background: #fffbeb; border-left: 4px solid #d69e2e; padding: 12px 16px; font-weight: 600; margin: 12px 0; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 14px; }}
  th, td {{ border: 1px solid #cbd5e0; padding: 8px 10px; text-align: left; vertical-align: top; }}
  th {{ background: #e3eaf2; }}
  h2 {{ font-size: 16px; color: #1f3a5f; border-bottom: 1px solid #d9e2ec; padding-bottom: 4px; margin-top: 22px; }}
</style>
</head>
<body>
  <div class="header">
    <h1>Протокол диагностики аномального поведения в КИС</h1>
    <div class="meta">Дата формирования: {now_str} | Конечное состояние: {self.current_state} | Версия: {html.escape(METADATA['version'])}</div>
  </div>

  <h2>1. Итоговое заключение</h2>
  <div class="card">
    <p><strong>Диагноз:</strong> {html.escape(node['diagnosis'])}</p>
    <p><strong>Уровень риска:</strong> <span class="badge">{html.escape(node['risk_level'])}</span></p>
    <p><strong>Ответственное подразделение:</strong> {html.escape(node['responsible_unit'])}</p>
    <p><strong>Нормативный контекст:</strong> {html.escape(node['normative_ref'])}</p>
  </div>

  <h2>2. Рекомендуемые меры</h2>
  <p>{html.escape(node['recommendation'])}</p>

  <h2>3. Обоснование вывода (Таблица 4)</h2>
  <p><strong>Маршрут узлов:</strong> {html.escape(route_str)}</p>
  <div class="rule">{html.escape(rule['id'] if rule else '')}: {html.escape(rule['formula'] if rule else '')}</div>
  <p>{html.escape(exp['explanation'])}</p>

  <h2>4. Цепочка собранных фактов</h2>
  <table>
    <thead><tr><th>Шаг</th><th>Узел</th><th>Вопрос экспертной системы</th><th>Выбранный ответ</th></tr></thead>
    <tbody>{''.join(history_rows)}</tbody>
  </table>
  {note_block}
</body>
</html>
"""


# Автоматическое тестирование всех 19 маршрутов, возврата назад, WHY/HOW и экспорта
if __name__ == "__main__":
    engine = InferenceEngine()

    for idx, rule in enumerate(PRODUCTION_RULES_LIST, start=1):
        engine.reset()
        assert not engine.is_finished()
        assert engine.get_explanation_data()["mode"] == "why"

        answers = rule["answers"]
        for step_i, ans in enumerate(answers):
            assert engine.get_explanation_data()["mode"] == "why"
            engine.submit_answer(ans)

            # Тест возврата на шаг назад на первом шаге каждого маршрута
            if step_i == 0:
                state_after = engine.current_state
                assert engine.step_back() is True
                assert engine.current_state == 1
                engine.submit_answer(ans)
                assert engine.current_state == state_after

        assert engine.is_finished(), f"{rule['id']}: поиск не завершился."
        assert engine.current_state == rule["target_state"], (
            f"{rule['id']}: ожидалось состояние {rule['target_state']}, получено {engine.current_state}."
        )

        exp_data = engine.get_explanation_data()
        assert exp_data["mode"] == "how", f"{rule['id']}: на финале ожидался режим 'how'."
        assert exp_data["fired_rule"]["id"] == rule["id"], (
            f"{rule['id']}: определено неверное правило {exp_data['fired_rule']}."
        )

        # Проверка генерации протоколов
        txt_report = engine.generate_protocol_text("Контрольный прогон")
        html_report = engine.generate_protocol_html("Контрольный прогон")
        assert rule["id"] in txt_report and rule["id"] in html_report

        diag = engine.get_current_node()["diagnosis"]
        risk = engine.get_current_node()["risk_level"]
        print(f"Маршрут {idx:2d} OK | {rule['id']:10s} -> [Состояние {engine.current_state:2d}] ({risk}) {diag}")

    print(f"\nВсе {len(PRODUCTION_RULES_LIST)} маршрутов, Блок объяснений, шаг «Назад» и экспорт отчетов проверены!")
