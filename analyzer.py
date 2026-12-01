from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd


class ResultAnalyzer:
    def __init__(self, results_path: str = "results.csv"):
        self.results_path = Path(results_path)

    def load_results(self) -> pd.DataFrame:
        if not self.results_path.exists() or self.results_path.stat().st_size == 0:
            return pd.DataFrame()
        df = pd.read_csv(self.results_path)
        df["score"] = pd.to_numeric(df["score"], errors="coerce")
        df["total_questions"] = pd.to_numeric(df["total_questions"], errors="coerce")
        df["accuracy_pct"] = pd.to_numeric(df["accuracy_pct"], errors="coerce")
        return df

    def get_rank_list(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df
        ranked = df.sort_values(
            by=["accuracy_pct", "score", "timestamp"],
            ascending=[False, False, True],
        ).reset_index(drop=True)
        ranked.insert(0, "rank", ranked.index + 1)
        return ranked[["rank", "candidate", "score", "total_questions", "accuracy_pct", "timestamp"]]

    def get_topic_weak_areas(self, df: pd.DataFrame, threshold_pct: float = 60.0) -> pd.DataFrame:
        if df.empty or "topic_breakdown" not in df.columns:
            return pd.DataFrame()

        rows = []
        for breakdown in df["topic_breakdown"].dropna():
            for part in str(breakdown).split(";"):
                part = part.strip()
                if ":" not in part or "/" not in part:
                    continue
                topic, ratio = part.split(":", 1)
                correct_s, total_s = ratio.split("/", 1)
                rows.append(
                    {
                        "topic": topic.strip(),
                        "correct": int(correct_s.strip()),
                        "total": int(total_s.strip()),
                    }
                )

        if not rows:
            return pd.DataFrame()

        topic_df = (
            pd.DataFrame(rows)
            .groupby("topic", as_index=False)[["correct", "total"]]
            .sum()
        )
        topic_df["accuracy_pct"] = (topic_df["correct"] / topic_df["total"]) * 100
        topic_df["accuracy_pct"] = topic_df["accuracy_pct"].round(2)
        topic_df["is_weak_area"] = topic_df["accuracy_pct"] < threshold_pct
        return topic_df.sort_values(by=["accuracy_pct", "topic"], ascending=[True, True]).reset_index(drop=True)

    def plot_score_histogram(self, df: pd.DataFrame, output_path: str = "score_histogram.png", show: bool = False) -> None:
        if df.empty:
            print("No results available to plot histogram.")
            return

        plt.figure(figsize=(8, 5))
        plt.hist(df["accuracy_pct"], bins=5, range=(0, 100), edgecolor="black")
        plt.title("Quiz Score Distribution (Accuracy %)")
        plt.xlabel("Accuracy (%)")
        plt.ylabel("Number of Attempts")
        plt.xticks([0, 20, 40, 60, 80, 100])
        plt.grid(axis="y", linestyle="--", alpha=0.5)
        plt.tight_layout()
        plt.savefig(output_path, dpi=150)
        if show:
            plt.show()
        plt.close()
        