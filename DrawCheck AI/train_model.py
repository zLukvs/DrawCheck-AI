import os
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support
)
from sklearn.dummy import DummyClassifier
from sklearn.pipeline import Pipeline


# --------------------------------
# 1. REZULTATŲ APLANKAS
# --------------------------------

os.makedirs("results", exist_ok=True)


# --------------------------------
# 2. DUOMENŲ NUSKAITYMAS
# --------------------------------

df = pd.read_csv(
    "drawcheck_ai_dataset_patobulintas_v3.csv"
)

print("\n--- DUOMENYS ---")
print("Duomenų kiekis:", len(df))

print("\nKategorijos:")
print(
    df["true_category"].value_counts()
)


# --------------------------------
# 3. INPUT IR TARGET
# --------------------------------

X = df["model_text"]
y = df["true_category"]


# --------------------------------
# 4. TRAIN / TEST PADALIJIMAS
# --------------------------------

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print("\nMokymo įrašų:", len(X_train))
print("Testavimo įrašų:", len(X_test))


# --------------------------------
# 5. BASELINE MODELIS
# --------------------------------

baseline = DummyClassifier(
    strategy="most_frequent"
)

baseline.fit(
    [[0]] * len(X_train),
    y_train
)

baseline_predictions = baseline.predict(
    [[0]] * len(X_test)
)

baseline_accuracy = accuracy_score(
    y_test,
    baseline_predictions
)

print("\n--- BASELINE ---")
print(
    "Accuracy:",
    round(baseline_accuracy, 3)
)

print(
    classification_report(
        y_test,
        baseline_predictions,
        zero_division=0
    )
)


# --------------------------------
# 6. PROPOSED MODELIS
# --------------------------------

model = Pipeline([
    (
        "tfidf",
        TfidfVectorizer(
            lowercase=True,
            analyzer="char_wb",
            ngram_range=(2, 5)
        )
    ),
    (
        "classifier",
        LogisticRegression(
            max_iter=1000
        )
    )
])

model.fit(
    X_train,
    y_train
)

predictions = model.predict(
    X_test
)


# --------------------------------
# 7. METRIKOS
# --------------------------------

accuracy = accuracy_score(
    y_test,
    predictions
)

precision, recall, f1, _ = (
    precision_recall_fscore_support(
        y_test,
        predictions,
        average="macro",
        zero_division=0
    )
)

print("\n--- PROPOSED MODEL ---")

print(
    "Accuracy:",
    round(accuracy, 3)
)

print(
    classification_report(
        y_test,
        predictions,
        zero_division=0
    )
)


# --------------------------------
# 8. CONFUSION MATRIX
# --------------------------------

labels = sorted(
    y.unique()
)

cm = confusion_matrix(
    y_test,
    predictions,
    labels=labels
)

cm_df = pd.DataFrame(
    cm,
    index=[
        f"True: {label}"
        for label in labels
    ],
    columns=[
        f"Pred: {label}"
        for label in labels
    ]
)

print("\n--- CONFUSION MATRIX ---")
print(cm_df)


# --------------------------------
# 9. KLAIDINGI SPĖJIMAI
# --------------------------------

results = pd.DataFrame({
    "text": X_test.values,
    "true_category": y_test.values,
    "predicted_category": predictions
})

errors = results[
    results["true_category"]
    != results["predicted_category"]
]

print(
    "\n--- NETEISINGAI KLASIFIKUOTI ĮRAŠAI ---"
)

if len(errors) == 0:
    print("Klaidų nėra.")
else:
    print(
        errors.to_string(
            index=False
        )
    )

print(
    "\nKlaidų skaičius:",
    len(errors),
    "iš",
    len(results)
)


# --------------------------------
# 10. MODELO IŠSAUGOJIMAS
# --------------------------------

joblib.dump(
    model,
    "drawcheck_model.joblib"
)

print(
    "\nModelis išsaugotas:"
    " drawcheck_model.joblib"
)


# --------------------------------
# 11. EKSPERIMENTO REZULTATŲ CSV
# --------------------------------

metrics_df = pd.DataFrame([
    {
        "model": "Baseline",
        "accuracy": baseline_accuracy,
        "precision_macro": None,
        "recall_macro": None,
        "f1_macro": None
    },
    {
        "model": "Proposed",
        "accuracy": accuracy,
        "precision_macro": precision,
        "recall_macro": recall,
        "f1_macro": f1
    }
])

metrics_df.to_csv(
    "results/model_metrics.csv",
    index=False,
    encoding="utf-8-sig"
)

cm_df.to_csv(
    "results/confusion_matrix.csv",
    encoding="utf-8-sig"
)

errors.to_csv(
    "results/model_errors.csv",
    index=False,
    encoding="utf-8-sig"
)

print(
    "\nEksperimento rezultatai išsaugoti:"
)

print(
    "- results/model_metrics.csv"
)

print(
    "- results/confusion_matrix.csv"
)

print(
    "- results/model_errors.csv"
)


# --------------------------------
# 12. RANKINIS TESTAVIMAS
# --------------------------------

print("\n--- RANKINIS TESTAVIMAS ---")

while True:

    text = input(
        "\nĮvesk brėžinio pavadinimą "
        "(arba exit): "
    )

    if text.lower() == "exit":
        print("Programa baigta.")
        break

    prediction = model.predict(
        [text]
    )[0]

    probabilities = model.predict_proba(
        [text]
    )[0]

    classes = model.classes_

    confidence = max(
        probabilities
    )

    print(
        "AI kategorija:",
        prediction
    )

    print(
        "Pasitikėjimas:",
        f"{confidence:.2%}"
    )

    print("\nTikimybės:")

    for category, probability in zip(
        classes,
        probabilities
    ):
        print(
            f"  {category}: "
            f"{probability:.2%}"
        )