import os
import re

import pymupdf
import joblib
import pandas as pd
import streamlit as st

# ================================================================
# PUSLAPIO NUSTATYMAI
# ================================================================

st.set_page_config(page_title="DrawCheck AI", page_icon="📐", layout="wide")


# ================================================================
# MODELO UŽKROVIMAS
# ================================================================

model = joblib.load("drawcheck_model.joblib")


# ================================================================
# BENDROS FUNKCIJOS
# ================================================================


def clean_text(text):
    """
    Sutvarko perteklinius tarpus.
    """
    if text is None:
        return ""

    text = text.replace("\n", " ")
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def extract_pdf_pages(uploaded_pdf):
    pdf_bytes = uploaded_pdf.getvalue()

    document = pymupdf.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    pages = []

    for page_number, page in enumerate(
        document,
        start=1
    ):
        try:
            text = page.get_text("text")

            words = page.get_text("words")

            pages.append({
                "page": page_number,
                "text": text or "",
                "words": words
            })

        except Exception as error:
            print(
                f"Nepavyko perskaityti "
                f"{page_number} psl.: {error}"
            )

    document.close()

    return pages


# ================================================================
# ŽINIARAŠČIO ATPAŽINIMAS
# ================================================================


def is_register_page(text):
    """
    Nustato, ar puslapis panašus į
    brėžinių / dokumentų žiniaraštį.
    """

    normalized = clean_text(text).lower()

    heading_keywords = [
        "brėžinių žiniaraštis",
        "breziniu ziniarastis",
        "brėžinių sąrašas",
        "breziniu sarasas",
    ]

    heading_found = any(keyword in normalized for keyword in heading_keywords)

    # Papildomas tikrinimas,
    # kad nepakaktų vieno atsitiktinio žodžio.
    column_keywords = [
        "brėžinio pavadinimas",
        "brezinio pavadinimas",
        "brėž. nr",
        "lapo",
        "laida",
    ]

    columns_found = sum(keyword in normalized for keyword in column_keywords)

    return heading_found and columns_found >= 2


# ================================================================
# ŽINIARAŠČIO DUOMENŲ IŠTRAUKIMAS
# ================================================================


def extract_register_pages(pages):

    register_pages = []
    register_mode = False

    # Brėžinio kodo požymiai
    code_pattern = re.compile(
        r"^[A-Z0-9]+(?:[-./_][A-Z0-9]+){2,}",
        re.IGNORECASE
    )

    for page_data in pages:

        text = page_data["text"]

        # ------------------------------------------------
        # 1. Aiškus žiniaraščio puslapis
        # ------------------------------------------------

        if is_register_page(text):

            register_pages.append(
                page_data
            )

            register_mode = True
            continue

        # ------------------------------------------------
        # 2. Galimas žiniaraščio tęsinys
        # ------------------------------------------------

        if register_mode:

            lines = [
                clean_text(line)
                for line in text.splitlines()
                if clean_text(line)
            ]

            if not lines:
                register_mode = False
                continue

            candidate_rows = []

            for line in lines:

                # Eilutė turi prasidėti panašiai kaip brėžinio kodas
                if not code_pattern.match(line):
                    continue

                # Atmetame akivaizdžias datas
                if re.fullmatch(
                    r"\d{4}-\d{2}-\d{2}",
                    line
                ):
                    continue

                # Atmetame grynai skaitinius matmenis / koordinates
                if re.fullmatch(
                    r"[\d.,\s]+",
                    line
                ):
                    continue

                candidate_rows.append(
                    line
                )

            # ------------------------------------------------
            # 3. Vertiname ne tik kiekį,
            # bet ir proporciją puslapyje
            # ------------------------------------------------

            candidate_count = len(
                candidate_rows
            )

            line_count = len(
                lines
            )

            candidate_ratio = (
                candidate_count / line_count
                if line_count > 0
                else 0
            )

            # Žiniaraščio tęsinys turi turėti:
            # - bent 5 panašius įrašus
            # - jie turi sudaryti bent 15 % puslapio teksto eilučių
            if (
                candidate_count >= 5
                and candidate_ratio >= 0.15
            ):

                register_pages.append(
                    page_data
                )

                continue

            # Jei struktūra nebeatitinka,
            # laikome, kad žiniaraštis baigėsi
            register_mode = False

    return register_pages

def extract_drawing_names(pages):

    register_pages = extract_register_pages(
        pages
    )

    found = []

    for page_data in register_pages:

        page_number = page_data["page"]
        words = page_data["words"]

        rows = []

        for word in words:

            x0, y0, x1, y1, text, *_ = word

            placed = False

            for row in rows:

                if abs(row["y"] - y0) < 3:

                    row["words"].append(
                        (x0, text)
                    )

                    placed = True
                    break

            if not placed:

                rows.append({
                    "y": y0,
                    "words": [
                        (x0, text)
                    ]
                })

        for row in rows:

            sorted_words = sorted(
                row["words"],
                key=lambda item: item[0]
            )

            texts = [
                item[1].strip()
                for item in sorted_words
                if item[1].strip()
            ]

            if len(texts) < 2:
                continue

            code_index = None

            for i, value in enumerate(texts):

                if (
                    len(value) >= 6
                    and re.search(r"\d", value)
                    and re.search(r"[-./_]", value)
                ):

                    code_index = i
                    break

            if code_index is None:
                continue

            remaining = texts[
                code_index:
            ]

            if len(remaining) < 2:
                continue

            drawing_code = remaining[0]
            if drawing_code.count("-") < 2 and drawing_code.count(".") < 2:
                continue
            sheet_number = ""
            revision = ""
            drawing_name = ""

            if (
                len(remaining) >= 4
                and re.fullmatch(
                    r"\d+",
                    remaining[1]
                )
                and re.fullmatch(
                    r"[A-Z0-9\-]+",
                    remaining[2],
                    re.IGNORECASE
                )
            ):

                sheet_number = remaining[1]
                revision = remaining[2]
                drawing_name = " ".join(
                    remaining[3:]
                )

            elif (
                len(remaining) >= 3
                and re.fullmatch(
                    r"\d+",
                    remaining[1]
                )
            ):

                sheet_number = remaining[1]
                drawing_name = " ".join(
                    remaining[2:]
                )

            else:

                drawing_name = " ".join(
                    remaining[1:]
                )

            drawing_name = clean_text(
                drawing_name
            )

            if len(drawing_name) < 3:
                continue

            bad_names = [
                "brėžinio pavadinimas",
                "brezinio pavadinimas",
                "dokumento pavadinimas",
                "pastabos",
                "atidavimo data",
                "laida",
                "lapas",
                "lapų"
            ]

            if drawing_name.lower() in bad_names:
                continue

            found.append({
                "page": page_number,
                "drawing_code": drawing_code,
                "sheet_number": sheet_number,
                "revision": revision,
                "drawing_name": drawing_name
            })

    if not found:

        return (
            pd.DataFrame(),
            register_pages
        )

    df = pd.DataFrame(
        found
    )

    df = df.drop_duplicates(
        subset=[
            "drawing_code",
            "drawing_name"
        ]
    )

    df = df.reset_index(
        drop=True
    )

    return (
        df,
        register_pages
    )


# ================================================================
# ANTRAŠTĖ
# ================================================================

st.title("📐 DrawCheck AI")

st.write("AI pagrįsta statybos brėžinių registro " "automatinio tikrinimo sistema.")

st.info(
    "Programa pagal brėžinio pavadinimą prognozuoja "
    "projekto dalį. Galima įkelti CSV registrą arba "
    "tekstinį PDF projekto dokumentą."
)


# ================================================================
# MODELO METRIKOS
# ================================================================

st.subheader("AI modelio rezultatai")

metrics_path = "results/model_metrics.csv"

if os.path.exists(metrics_path):
    metrics_df = pd.read_csv(metrics_path)

    baseline_rows = metrics_df[metrics_df["model"] == "Baseline"]

    proposed_rows = metrics_df[metrics_df["model"] == "Proposed"]

    if not baseline_rows.empty and not proposed_rows.empty:
        baseline_row = baseline_rows.iloc[0]

        proposed_row = proposed_rows.iloc[0]

        col1, col2, col3 = st.columns(3)

        col1.metric("Baseline accuracy", f"{baseline_row['accuracy']:.0%}")

        col2.metric("Proposed accuracy", f"{proposed_row['accuracy']:.0%}")

        col3.metric("Proposed Macro F1", f"{proposed_row['f1_macro']:.2f}")

else:
    st.warning("Modelio metrikų failas nerastas. " "Paleiskite train_model.py.")


st.divider()


# ================================================================
# FAILO ĮKĖLIMAS
# ================================================================

uploaded_file = st.file_uploader(
    "Įkelkite CSV registrą arba PDF projekto dokumentą", type=["csv", "pdf"]
)


# ================================================================
# JEIGU FAILAS ĮKELTAS
# ================================================================

if uploaded_file is not None:
    file_name = uploaded_file.name.lower()

    # ============================================================
    # CSV REŽIMAS
    # ============================================================

    if file_name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)

        st.header("CSV registro patikra")

        st.subheader("Įkeltas registras")

        st.dataframe(df, use_container_width=True)

        required_columns = ["drawing_name", "registered_category"]

        missing_columns = [
            column for column in required_columns if column not in df.columns
        ]

        if missing_columns:
            st.error("CSV faile trūksta šių stulpelių: " + ", ".join(missing_columns))

        else:
            drawing_texts = df["drawing_name"].fillna("").astype(str)

            predictions = model.predict(drawing_texts)

            probabilities = model.predict_proba(drawing_texts)

            df["ai_category"] = predictions

            df["ai_confidence"] = probabilities.max(axis=1)

            df["category_match"] = df["registered_category"] == df["ai_category"]

            # ----------------------------------------------------
            # TRŪKSTAMI LAUKAI
            # ----------------------------------------------------

            important_fields = ["drawing_name", "registered_category"]

            if "drawing_code" in df.columns:
                important_fields.append("drawing_code")

            if "revision" in df.columns:
                important_fields.append("revision")

            df["missing_fields"] = df[important_fields].isna().any(axis=1)

            # ----------------------------------------------------
            # DUBLIKATAI
            # ----------------------------------------------------

            duplicate_columns = []

            if "drawing_code" in df.columns:
                duplicate_columns.append("drawing_code")

            if "revision" in df.columns:
                duplicate_columns.append("revision")

            if duplicate_columns:
                df["duplicate_record"] = df.duplicated(
                    subset=duplicate_columns, keep=False
                )

            else:
                df["duplicate_record"] = False

            # ----------------------------------------------------
            # AI PASITIKĖJIMO RIBA
            # ----------------------------------------------------

            confidence_threshold = st.slider(
                "AI pasitikėjimo perspėjimo riba",
                min_value=0.40,
                max_value=0.90,
                value=0.60,
                step=0.05,
            )

            df["low_confidence"] = df["ai_confidence"] < confidence_threshold

            # ----------------------------------------------------
            # STATUSAS
            # ----------------------------------------------------

            df["status"] = "OK"

            df.loc[df["low_confidence"], "status"] = "ŽEMAS AI PASITIKĖJIMAS"

            df.loc[~df["category_match"], "status"] = "KATEGORIJOS NEATITIKIMAS"

            df.loc[df["missing_fields"], "status"] = "TRŪKSTA DUOMENŲ"

            df.loc[df["duplicate_record"], "status"] = "GALIMAS DUBLIKATAS"

            df["ai_confidence_percent"] = (df["ai_confidence"] * 100).round(1)

            # ----------------------------------------------------
            # SUVESTINĖ
            # ----------------------------------------------------

            st.subheader("Patikros suvestinė")

            col1, col2, col3, col4, col5 = st.columns(5)

            col1.metric("Įrašų skaičius", len(df))

            col2.metric("Kategorijų neatitikimai", (~df["category_match"]).sum())

            col3.metric("Trūkstami duomenys", df["missing_fields"].sum())

            col4.metric("Galimi dublikatai", df["duplicate_record"].sum())

            col5.metric("Žemas AI pasitikėjimas", df["low_confidence"].sum())

            # ----------------------------------------------------
            # REZULTATŲ STULPELIAI
            # ----------------------------------------------------

            result_columns = [
                "drawing_name",
                "registered_category",
                "ai_category",
                "ai_confidence_percent",
                "status",
            ]

            if "drawing_code" in df.columns:
                result_columns.insert(1, "drawing_code")

            if "revision" in df.columns:
                result_columns.insert(2, "revision")

            # ----------------------------------------------------
            # FILTRAI
            # ----------------------------------------------------

            filter_option = st.selectbox(
                "Rodyti įrašus", ["Visi", "Tik OK", "Tik problemos"]
            )

            if filter_option == "Tik OK":
                display_df = df[df["status"] == "OK"]

            elif filter_option == "Tik problemos":
                display_df = df[df["status"] != "OK"]

            else:
                display_df = df

            st.subheader("Patikros rezultatai")

            st.dataframe(display_df[result_columns], use_container_width=True)

            # ----------------------------------------------------
            # CSV EKSPORTAS
            # ----------------------------------------------------

            csv_result = df.to_csv(index=False).encode("utf-8-sig")

            st.download_button(
                "📥 Atsisiųsti patikros rezultatus",
                csv_result,
                "drawcheck_ai_results.csv",
                "text/csv",
            )

    # ============================================================
    # PDF REŽIMAS
    # ============================================================

    elif file_name.endswith(".pdf"):
        st.header("PDF projekto analizė")

        with st.spinner("Skaitomas PDF..."):
            pages = extract_pdf_pages(uploaded_file)

        st.write(f"Perskaityta PDF puslapių: " f"**{len(pages)}**")

        if not pages:
            st.error("PDF teksto nepavyko perskaityti. " "Failui gali reikėti OCR.")

        else:
            pdf_df, register_pages = extract_drawing_names(pages)

            # ----------------------------------------------------
            # ŽINIARAŠČIO PUSLAPIŲ INFORMACIJA
            # ----------------------------------------------------

            st.write("Aptikta žiniaraščio puslapių:", len(register_pages))

            if register_pages:
                detected_pages = [item["page"] for item in register_pages]

                st.caption(
                    "Žiniaraščio puslapiai: " + ", ".join(map(str, detected_pages))
                )

            # ----------------------------------------------------
            # JEIGU NIEKO NERASTA
            # ----------------------------------------------------

            if pdf_df.empty:
                st.warning(
                    "PDF tekstas perskaitytas, "
                    "bet nepavyko automatiškai "
                    "atpažinti žiniaraščio įrašų."
                )

            # ----------------------------------------------------
            # JEIGU BRĖŽINIAI RASTI
            # ----------------------------------------------------

            else:
                predictions = model.predict(pdf_df["drawing_name"])

                probabilities = model.predict_proba(pdf_df["drawing_name"])

                pdf_df["ai_category"] = predictions

                pdf_df["ai_confidence"] = probabilities.max(axis=1)

                pdf_df["ai_confidence_percent"] = (pdf_df["ai_confidence"] * 100).round(
                    1
                )

                # ------------------------------------------------
                # SUVESTINĖ
                # ------------------------------------------------

                st.success(f"Rasta brėžinių įrašų: " f"{len(pdf_df)}")

                # ------------------------------------------------
                # AI KATEGORIJŲ SUVESTINĖ
                # ------------------------------------------------

                pdf_df["confidence_status"] = (
                    pdf_df["ai_confidence_percent"]
                    .apply(
                        lambda value:
                        "Aukštas"
                        if value >= 75
                        else "Vidutinis"
                        if value >= 60
                        else "Žemas - reikalinga žmogaus patikra"
                    )
                )

                category_counts = pdf_df["ai_category"].value_counts()

                architecture_count = category_counts.get(
                    "Architektūra",
                    0
                )

                structures_count = category_counts.get(
                    "Konstrukcijos",
                    0
                )

                engineering_count = category_counts.get(
                    "Inžinerinės sistemos",
                    0
                )

                st.subheader(
                    "AI klasifikavimo suvestinė"
                )

                col1, col2, col3, col4 = st.columns(4)

                col1.metric(
                    "Viso brėžinių",
                    len(pdf_df)
                )

                col2.metric(
                    "Architektūra",
                    architecture_count
                )

                col3.metric(
                    "Konstrukcijos",
                    structures_count
                )

                col4.metric(
                    "Inžinerinės sistemos",
                    engineering_count
                )

                # --------------------------------
                # LENTELĖ
                # --------------------------------

                st.subheader(
                    "Iš PDF nuskaityti brėžiniai"
                )

                st.dataframe(
                    pdf_df[
                        [
                            "page",
                            "drawing_code",
                            "sheet_number",
                            "revision",
                            "drawing_name",
                            "ai_category",
                            "ai_confidence_percent",
                            "confidence_status",
                        ]
                    ],
                    use_container_width=True
                )

                pdf_csv = (
                    pdf_df.to_csv(
                        index=False
                    ).encode(
                        "utf-8-sig"
                    )
                )

                st.download_button(
                    "📥 Atsisiųsti iš PDF sukurtą registrą",
                    pdf_csv,
                    "drawcheck_pdf_registras.csv",
                    "text/csv"
                )


# ================================================================
# VIENO BRĖŽINIO TESTAS
# ================================================================

st.divider()


st.subheader("Vieno brėžinio AI testas")


manual_text = st.text_input("Įveskite brėžinio pavadinimą")


if manual_text:
    prediction = model.predict([manual_text])[0]

    probabilities = model.predict_proba([manual_text])[0]

    confidence = max(probabilities)
    confidence_percent = confidence * 100

    if confidence_percent >= 75:
        confidence_label = "Aukštas pasitikėjimas"

    elif confidence_percent >= 60:
        confidence_label = "Vidutinis pasitikėjimas"

    else:
        confidence_label = (
            "Žemas pasitikėjimas - "
            "rekomenduojama žmogaus patikra"
        )

    st.success(
        f"AI kategorija: {prediction}"
    )

    st.write(
        "Pasitikėjimas:",
        f"{confidence:.1%}"
    )

    if confidence_percent >= 75:
        st.success(
            confidence_label
        )

    elif confidence_percent >= 60:
        st.warning(
            confidence_label
        )

    else:
        st.error(
            confidence_label
        )

    probability_df = pd.DataFrame(
        {"Kategorija": model.classes_, "Tikimybė (%)": (probabilities * 100).round(1)}
    )

    st.dataframe(probability_df, use_container_width=True)
