from analyzer import ResultAnalyzer
from quiz_engine import QuizEngine


def main() -> None:
    engine = QuizEngine(questions_path="questions.json", results_path="results.csv")
    analyzer = ResultAnalyzer(results_path="results.csv")

    while True:
        print("\n=== Quiz Engine & Result Analyzer ===")
        print("1. Take Quiz")
        print("2. View Rank List (sort_values)")
        print("3. View Topic-wise Weak Areas")
        print("4. Generate Score Distribution Histogram")
        print("5. Exit")

        choice = input("Select an option (1-5): ").strip()

        if choice == "1":
            name = input("Enter candidate name: ").strip()
            record = engine.run_quiz(candidate=name)
            print(f"\nCompleted! Score: {record['score']}/{record['total_questions']} ({record['accuracy_pct']}%)")

        elif choice == "2":
            df = analyzer.load_results()
            ranks = analyzer.get_rank_list(df)
            if ranks.empty:
                print("No attempts recorded yet.")
            else:
                print("\n--- Rank List ---")
                print(ranks.to_string(index=False))

        elif choice == "3":
            df = analyzer.load_results()
            weak_df = analyzer.get_topic_weak_areas(df, threshold_pct=60.0)
            if weak_df.empty:
                print("No topic data available yet.")
            else:
                print("\n--- Topic-wise Performance (< 60% flagged as weak) ---")
                print(weak_df.to_string(index=False))

        elif choice == "4":
            df = analyzer.load_results()
            analyzer.plot_score_histogram(df, output_path="score_histogram.png", show=True)
            print("Histogram saved to score_histogram.png")

        elif choice == "5":
            print("Exiting. Best of luck with your capstone!")
            break
        else:
            print("Invalid choice. Pick 1-5.")


if __name__ == "__main__":
    main()
    