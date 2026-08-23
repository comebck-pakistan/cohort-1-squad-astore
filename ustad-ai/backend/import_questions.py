import csv
from pathlib import Path

from app.database import SessionLocal
from app.models import Question

CSV_PATH = Path(__file__).resolve().parent / "data" / "questions.csv"

with SessionLocal.begin() as db:
    db.query(Question).delete()

    with CSV_PATH.open(newline="", encoding="utf-8") as file:

        reader = csv.DictReader(file)

        for row in reader:

            question = Question(

                subject=row["subject"],
                topic=row["topic"],
                question=row["question"],

                option_a=row["option_a"],
                option_b=row["option_b"],
                option_c=row["option_c"],
                option_d=row["option_d"],

                correct_option=int(row["correct_option"]),

                difficulty=row["difficulty"],

                source=row["source"],

                explanation=row["explanation"]

            )

            db.add(question)

print("Questions imported successfully!")
