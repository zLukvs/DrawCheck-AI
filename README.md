# DrawCheck AI

**DrawCheck AI** – studentinis projektas, skirtas brėžinių registro tikrinimui ir automatiniam brėžinių priskyrimui projekto dalims. Programa sukurta naudojant „Streamlit“, o klasifikavimas atliekamas pagal brėžinių pavadinimų tekstą.

## Pagrindinės funkcijos

- CSV formato brėžinių registro įkėlimas ir tikrinimas.
- Automatinis projekto žiniaraščio aptikimas PDF dokumente ir jo duomenų nuskaitymas.
- AI klasifikacija į tris klases: **Architektūra**, **Konstrukcijos**, **Inžinerinės sistemos**.
- Klasifikacijos patikimumo (`confidence`) rodymas, padedantis atrinkti žmogaus patikros reikalaujančius įrašus.
- Vieno brėžinio pavadinimo testas.
- Tikrinimo rezultatų eksportas.
- Modelio vertinimo metrikų rodymas programoje iš `results/model_metrics.csv`.

## Diegimas ir paleidimas

Reikalinga įdiegta „Python“ ir projekto failai. Terminale atidarykite projekto **DrawCheck AI** aplanką, kuriame yra `app.py` ir `requirements.txt`.

1. Įdiekite priklausomybes:

   ```bash
   pip install -r requirements.txt
   ```

2. Paleiskite programą:

   ```bash
   python -m streamlit run app.py
   ```

3. Naršyklėje atidarykite terminale pateiktą vietinį adresą.

Priklausomybės apima `streamlit`, `pandas`, `scikit-learn`, `joblib` ir `pymupdf`. Diegimui naudokite projekto `requirements.txt`.

## Failų struktūra

Toliau pateikti pagrindiniai failai; mokymo duomenų ir išsaugoto modelio failų vietas tikrinkite projekto kode.

```text
DrawCheck AI/
├── app.py                     # Streamlit programa
├── train_model.py             # Modelio mokymas ir vertinimas
├── requirements.txt           # Python priklausomybės
├── README.md                  # Projekto aprašymas
└── results/
    └── model_metrics.csv      # Programoje rodomos modelio metrikos
```

Projektui taip pat reikalingi mokymo duomenys ir išsaugoti modelio artefaktai, kurių kelius naudoja `train_model.py` bei `app.py`.

## Naudojimas

Įkelkite CSV registrą arba tekstinį PDF projektą. CSV stulpelių pavadinimai ir duomenų struktūra turi atitikti programos tikėtiną formatą. PDF atveju programa bando automatiškai aptikti projekto žiniaraštį ir nuskaityti jo įrašus.

Peržiūrėkite tikrinimo rezultatus, AI pasiūlytą klasę ir jos patikimumą. Neaiškius įrašus patikrinkite rankiniu būdu, o rezultatus išsaugokite naudodami eksporto funkciją. Atskirą pavadinimą galima išbandyti vieno brėžinio testu.

### Patikimumo lygiai

| Confidence | Lygis | Rekomenduojamas veiksmas |
| --- | --- | --- |
| ≥ 75 % | Aukštas | Peržiūrėti pagal projekto poreikį |
| ≥ 60 % ir < 75 % | Vidutinis | Papildomai įvertinti pasiūlytą klasę |
| < 60 % | Žemas | Reikalinga žmogaus patikra |

`Confidence` yra modelio įvertis, o ne garantija, kad klasė teisinga. Net aukšto patikimumo rezultatas gali būti klaidingas.

## Modelio mokymas ir veikimas

`train_model.py` naudoja **TF-IDF** tekstui paversti skaitiniais požymiais ir **Logistic Regression** klasifikatorių brėžinių pavadinimams priskirti vienai iš trijų klasių.

Palyginimui naudojamas bazinis modelis – **DummyClassifier**. Jis pateikia paprastą atskaitos rezultatą, su kuriuo galima lyginti tekstą naudojančio klasifikatoriaus veikimą.

Vertinimo metrikos rodomos programoje iš `results/model_metrics.csv`. Konkrečios reikšmės čia nefiksuojamos, nes jos gali keistis atnaujinus duomenis ar pertreniravus modelį.

### Kaip pertreniruoti modelį

1. Pagal `train_model.py` nurodytą kelią atnaujinkite mokymo duomenis. Išlaikykite esamą formatą ir trijų klasių žymėjimą.
2. Patikrinkite pavadinimus ir jų klases: pašalinkite klaidingas žymas, papildykite trumpų bei dviprasmių pavadinimų pavyzdžius.
3. Projekto aplanke paleiskite:

   ```bash
   python train_model.py
   ```

4. Patikrinkite mokymo išvestį, atnaujintus modelio artefaktus ir `results/model_metrics.csv`. Įsitikinkite, kad `app.py` naudoja atnaujinto modelio kelią.
5. Iš naujo paleiskite „Streamlit“ programą ir patikrinkite kelis žinomus pavyzdžius.

## Testavimo pastabos

- Išbandykite kiekvienos iš trijų klasių aiškius pavadinimus ir trumpus, dviprasmius įrašus.
- Patikrinkite patikimumo ribas ties 60 % ir 75 %: 60 % priklauso vidutiniam, o 75 % – aukštam lygiui.
- CSV tikrinimui naudokite tinkamo formato registrą ir failą su trūkstamais ar tuščiais laukais; įvertinkite programos pranešimus.
- PDF nuskaitytus įrašus palyginkite su originaliu žiniaraščiu: patikrinkite eilučių skaičių, pavadinimus ir stulpelių atitikimą.
- Eksportuotus rezultatus palyginkite su programoje matomais duomenimis.
- Po pertreniravimo peržiūrėkite klasifikatoriaus ir bazinio modelio metrikas. Vertinimo duomenys neturėtų dubliuoti mokymo įrašų.

Šios pastabos yra siūlomas patikros planas, o ne patvirtinimas, kad visi bandymai jau atlikti.

## Žinomi apribojimai

- PDF nuskaitymui reikalingas **tekstinis PDF**. Skenuotiems dokumentams reikėtų papildomo OCR teksto atpažinimo etapo.
- PDF parseris remiasi žiniaraščio struktūra. Kitoks lentelės išdėstymas, antraštės ar per kelias eilutes išskaidyti įrašai gali lemti nepilną arba netikslų nuskaitymą.
- Trumpi ir dviprasmiai pavadinimai gali turėti žemą `confidence` ir reikalauti žmogaus patikros.
- Klasifikavimas remiasi tekstu ir mokymo duomenimis; modelis neanalizuoja paties brėžinio geometrijos ar grafinio turinio.
- Programa skirta padėti tikrinti registrą. Galutinį sprendimą dėl neaiškių įrašų priima žmogus.
