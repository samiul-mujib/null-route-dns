
"""Generate charts from the experiment CSV files in results/."""

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

RESULTS_DIR = Path("results")
CHARTS_DIR = RESULTS_DIR / "charts"


def main():
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    files = list(RESULTS_DIR.glob("*.csv"))

    if not files:
        print("No CSV files found in results/. Run the experiments first.")
        return

    latency_data = []
    response_data = []

    for file in files:
        try:
            df = pd.read_csv(file)
        except Exception as error:
            print(f"Skipping {file.name}: {error}")
            continue

        if "ms" in df.columns:
            values = pd.to_numeric(df["ms"], errors="coerce").dropna()

            if not values.empty:
                latency_data.append({
                    "experiment": file.stem,
                    "average_ms": values.mean()
                })

        if "rcode" in df.columns:
            counts = df["rcode"].value_counts()
            for code, count in counts.items():
                response_data.append({
                    "file": file.stem,
                    "rcode": code,
                    "count": count
                })

    if latency_data:
        latency = pd.DataFrame(latency_data)

        plt.figure(figsize=(10, 6))
        plt.bar(latency["experiment"], latency["average_ms"])
        plt.title("Average DNS Lookup Time")
        plt.xlabel("Experiment CSV")
        plt.ylabel("Average response time (ms)")
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        plt.savefig(CHARTS_DIR / "average_latency.png")
        plt.close()

        print("Created average_latency.png")

    if response_data:
        responses = pd.DataFrame(response_data)
        pivot = responses.pivot_table(
            index="file",
            columns="rcode",
            values="count",
            fill_value=0
        )

        pivot.plot(kind="bar", figsize=(10, 6))
        plt.title("DNS Response Codes")
        plt.xlabel("Experiment CSV")
        plt.ylabel("Number of responses")
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        plt.savefig(CHARTS_DIR / "response_codes.png")
        plt.close()

        print("Created response_codes.png")

    print(f"Charts saved in: {CHARTS_DIR}")


if __name__ == "__main__":
    main()
