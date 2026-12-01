import csv
import json
import random
from datetime import datetime
from pathlib import Path


class Question:
    def __init__(self, q_id: str, topic: str, prompt: str, answer):
        self.q_id = q_id
        self.topic = topic
        self.prompt = prompt
        self.answer = answer

    def ask(self) -> str:
        raise NotImplementedError("Subclasses must implement ask().")

    def check_answer(self, user_input) -> bool:
        raise NotImplementedError("Subclasses must implement check_answer().")


class MCQQuestion(Question):
    def __init__(self, q_id: str, topic: str, prompt: str, options: list[str], answer: str):
        super().__init__(q_id, topic, prompt, answer)
        self.options = list(options)

    def ask(self) -> str:
        shuffled_options = self.options.copy()
        random.shuffle(shuffled_options)

        print(f"\n[{self.topic}] {self.prompt}")
        option_map = {}
        for idx, opt in enumerate(shuffled_options, start=1):
            label = str(idx)
            option_map[label] = opt
            print(f"  {label}. {opt}")

        while True:
            choice = input("Enter option number or exact text: ").strip()
            if choice in option_map:
                return option_map[choice]
            if choice:
                return choice
            print("Please enter a valid option.")

    def check_answer(self, user_input) -> bool:
        return str(user_input).strip().lower() == str(self.answer).strip().lower()


class TrueFalseQuestion(Question):
    TRUE_VALUES = {"true", "t", "1", "yes", "y"}
    FALSE_VALUES = {"false", "f", "0", "no", "n"}

    def __init__(self, q_id: str, topic: str, prompt: str, answer: bool):
        super().__init__(q_id, topic, prompt, bool(answer))

    def ask(self) -> bool:
        print(f"\n[{self.topic}] {self.prompt} (True / False)")
        while True:
            raw = input("Enter True/False (T/F): ").strip().lower()
            if raw in self.TRUE_VALUES:
                return True
            if raw in self.FALSE_VALUES:
                return False
            print("Invalid input. Type True/False or T/F.")

    def check_answer(self, user_input) -> bool:
        if isinstance(user_input, bool):
            parsed = user_input
        else:
            val = str(user_input).strip().lower()
            if val in self.TRUE_VALUES:
                parsed = True
            elif val in self.FALSE_VALUES:
                parsed = False
            else:
                return False
        return parsed is self.answer


class QuizEngine:
    CSV_HEADERS = [
        "timestamp",
        "candidate",
        "score",
        "total_questions",
        "accuracy_pct",
        "topic_breakdown",
    ]

    def __init__(self, questions_path: str = "questions.json", results_path: str = "results.csv"):
        self.questions_path = Path(questions_path)
        self.results_path = Path(results_path)
        self.questions: list[Question] = self._load_questions()

    def _load_questions(self) -> list[Question]:
        with self.questions_path.open("r", encoding="utf-8") as f:
            raw_items = json.load(f)

        loaded: list[Question] = []
        for item in raw_items:
            q_type = item["type"].strip().lower()
            if q_type == "mcq":
                loaded.append(
                    MCQQuestion(
                        q_id=item["id"],
                        topic=item["topic"],
                        prompt=item["question"],
                        options=item["options"],
                        answer=item["answer"],
                    )
                )
            elif q_type in {"tf", "truefalse", "true_false"}:
                loaded.append(
                    TrueFalseQuestion(
                        q_id=item["id"],
                        topic=item["topic"],
                        prompt=item["question"],
                        answer=item["answer"],
                    )
                )
            else:
                raise ValueError(f"Unsupported question type: {item['type']}")
        return loaded

    def run_quiz(self, candidate: str, num_questions: int | None = None) -> dict:
        pool = self.questions.copy()
        random.shuffle(pool)
        if num_questions is not None:
            pool = pool[: min(num_questions, len(pool))]

        score = 0
        topic_stats: dict[str, dict[str, int]] = {}

        for q in pool:
            user_ans = q.ask()
            is_correct = q.check_answer(user_ans)
            if is_correct:
                score += 1
                print("Correct!")
            else:
                print(f"Incorrect! Expected: {q.answer}")

            stats = topic_stats.setdefault(q.topic, {"correct": 0, "total": 0})
            stats["total"] += 1
            if is_correct:
                stats["correct"] += 1

        total = len(pool)
        accuracy_pct = round((score / total) * 100, 2) if total else 0.0
        topic_summary = "; ".join(
            f"{topic}:{s['correct']}/{s['total']}" for topic, s in sorted(topic_stats.items())
        )

        record = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "candidate": candidate.strip() or "Anonymous",
            "score": score,
            "total_questions": total,
            "accuracy_pct": accuracy_pct,
            "topic_breakdown": topic_summary,
        }
        self._append_result(record)
        return record

    def _append_result(self, record: dict) -> None:
        file_exists = self.results_path.exists() and self.results_path.stat().st_size > 0
        with self.results_path.open("a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.CSV_HEADERS)
            if not file_exists:
                writer.writeheader()
            writer.writerow(record)