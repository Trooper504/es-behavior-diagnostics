# knowledge_base.py
# Модуль загрузки и проверки целостности внешней базы знаний (knowledge_base.json)
# для реляционной экспертной системы диагностики информационного поведения в КИС.

import json
import os
import sys
from collections import deque


def resource_path(relative_path: str) -> str:
    """
    Возвращает абсолютный путь к ресурсу.
    Корректно работает как при запуске из исходного кода,
    так и внутри собранного исполняемого файла PyInstaller (--onefile).
    """
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def load_knowledge_base(json_filename: str = "knowledge_base.json") -> dict:
    """Загружает базу знаний из JSON и преобразует строковые ключи состояний в int."""
    filepath = resource_path(json_filename)
    with open(filepath, "r", encoding="utf-8") as f:
        raw = json.load(f)

    questions_answers = {int(k): v for k, v in raw["questions_answers"].items()}
    explanations = {int(k): v for k, v in raw["explanations"].items()}
    transition_table = raw["transition_table"]
    production_rules_list = raw["production_rules"]

    # Индексация продукционных правил по кортежу ответов для точного разграничения маршрутов
    production_rules_by_path = {
        tuple(rule["answers"]): rule for rule in production_rules_list
    }

    return {
        "metadata": raw["metadata"],
        "transition_table": transition_table,
        "questions_answers": questions_answers,
        "explanations": explanations,
        "production_rules_list": production_rules_list,
        "production_rules_by_path": production_rules_by_path,
    }


def validate_knowledge_base(kb: dict) -> dict:
    """
    Выполняет комплексную проверку целостности базы знаний:
    1. Наличие всех узлов из Таблицы переходов в Таблице 2 и Таблице 4.
    2. Соответствие флага end_of_search типу узла (question / solution).
    3. Соответствие режима объяснения (start / why / how) типу узла.
    4. Достижимость всех состояний из начального узла 0 и отсутствие циклов.
    5. Корректность и полноту всех продукционных правил.
    """
    transitions = kb["transition_table"]
    qa = kb["questions_answers"]
    explanations = kb["explanations"]
    rules_list = kb["production_rules_list"]
    rules_by_path = kb["production_rules_by_path"]

    assert 0 in qa and qa[0]["type"] == "start", "Начальное состояние 0 должно иметь тип 'start'."
    assert set(qa.keys()) == set(explanations.keys()), (
        "Наборы состояний в Таблице 2 (questions_answers) и Таблице 4 (explanations) не совпадают."
    )

    # Проверка соответствия типа узла и режима в Таблице 4 («Объяснения»)
    expected_mode_map = {"start": "start", "question": "why", "solution": "how"}
    for state_id, node in qa.items():
        node_type = node["type"]
        exp_mode = explanations[state_id]["mode"]
        assert exp_mode == expected_mode_map[node_type], (
            f"Состояние {state_id}: тип '{node_type}' не соответствует режиму '{exp_mode}'."
        )
        if node_type == "solution":
            for req_field in ("diagnosis", "risk_level", "responsible_unit", "recommendation", "text"):
                assert req_field in node and node[req_field], (
                    f"В конечном состоянии {state_id} отсутствует обязательное поле '{req_field}'."
                )

    # Проверка переходов Таблицы 1
    adj = {}
    seen_pairs = set()
    for row in transitions:
        s, e, flag, ans = row["start_state"], row["end_state"], row["end_of_search"], row["answer"]
        assert s in qa, f"Начальное состояние {s} отсутствует в Таблице 2."
        assert e in qa, f"Конечное состояние {e} отсутствует в Таблице 2."
        assert (s, ans) not in seen_pairs, f"Дублирующийся ответ '{ans}' для состояния {s}."
        seen_pairs.add((s, ans))

        if flag == 1:
            assert qa[e]["type"] == "solution", f"Состояние {e} при end_of_search=1 должно быть 'solution'."
        else:
            assert qa[e]["type"] == "question", f"Состояние {e} при end_of_search=0 должно быть 'question'."

        adj.setdefault(s, []).append((e, flag, ans))

    # Проверка отсутствия висячих вопросов и достижимости всех состояний из узла 0 (BFS)
    visited = set()
    queue = deque([0])
    while queue:
        curr = queue.popleft()
        visited.add(curr)
        if qa[curr]["type"] in ("start", "question"):
            assert curr in adj and len(adj[curr]) > 0, f"Узел {curr} не имеет исходящих переходов."
            for nxt, _, _ in adj[curr]:
                if nxt not in visited:
                    queue.append(nxt)

    unreachable = set(qa.keys()) - visited
    assert not unreachable, f"Обнаружены недостижимые состояния: {unreachable}"

    # Проверка всех маршрутов дерева (DFS) на точное совпадение с продукционными правилами
    discovered_paths = set()

    def dfs(state: int, path_answers: list, visited_on_branch: set):
        if qa[state]["type"] == "solution":
            path_tuple = tuple(path_answers)
            assert path_tuple in rules_by_path, (
                f"Для маршрута {path_tuple} -> состояние {state} не задано продукционное правило."
            )
            rule = rules_by_path[path_tuple]
            assert rule["target_state"] == state, (
                f"{rule['id']}: ожидалось состояние {rule['target_state']}, фактически {state}."
            )
            discovered_paths.add(path_tuple)
            return

        for nxt, _, ans in adj.get(state, []):
            assert nxt not in visited_on_branch, f"Обнаружен цикл на переходе {state} -> {nxt}!"
            next_answers = path_answers if state == 0 else path_answers + [ans]
            dfs(nxt, next_answers, visited_on_branch | {nxt})

    dfs(0, [], {0})

    assert len(discovered_paths) == len(rules_list), (
        f"Число маршрутов дерева ({len(discovered_paths)}) не совпадает с числом правил ({len(rules_list)})."
    )

    return {
        "states_count": len(qa),
        "questions_count": sum(1 for n in qa.values() if n["type"] == "question"),
        "solutions_count": sum(1 for n in qa.values() if n["type"] == "solution"),
        "transitions_count": len(transitions),
        "rules_count": len(rules_list),
    }


# Загрузка данных при импорте модуля
KB = load_knowledge_base()
METADATA = KB["metadata"]
TRANSITION_TABLE = KB["transition_table"]
QUESTIONS_ANSWERS = KB["questions_answers"]
EXPLANATIONS = KB["explanations"]
PRODUCTION_RULES_LIST = KB["production_rules_list"]
PRODUCTION_RULES_BY_PATH = KB["production_rules_by_path"]


if __name__ == "__main__":
    stats = validate_knowledge_base(KB)
    print("Проверка целостности базы знаний пройдена успешно:")
    print(f"  Всего состояний:          {stats['states_count']} (вопросов: {stats['questions_count']}, решений: {stats['solutions_count']})")
    print(f"  Переходов (Таблица 1):    {stats['transitions_count']}")
    print(f"  Продукционных правил:     {stats['rules_count']}")
