# Car Data Hub

Final exam project (Data Collection): web scraping of two car listing websites with Selenium, data cleaning, SQL database, Streamlit application and evaluation forms.

## Links
- Deployed application: TO_COMPLETE
- Presentation video: TO_COMPLETE
- Kobo evaluation form: https://ee.kobotoolbox.org/x/Ow6k1IBn
- Google Forms evaluation form: https://docs.google.com/forms/d/e/1FAIpQLSeXr2l9i2FmipeDpUfT4A51j5B9g_LrI2WLX2Ko-AorS2Az9A/viewform

## Data sources
- Dakar-Auto: https://dakar-auto.com/senegal/voitures-4
- Gaaraas: https://www.gaaraas.com/fr/users/dakar-auto

## Repository content
| File | Role |
|---|---|
| `Data_Collection_Final_Exam.ipynb` | Notebook: Selenium scraping, cleaning, missing values, SQL database, results |
| `app.py` | Streamlit application (scraping, raw data download, dashboard, forms) |
| `scraper.py` | Scraping and cleaning functions used by the application |
| `database.py` | Reading and writing the SQLite database |
| `Cars.db` | SQLite database: tables `Dakar_auto_table` and `Gaaraas_table` (cleaned data) |
| `data/raw/` | Raw data collected with the Web Scraper extension (no cleaning) |
| `requirements.txt`, `packages.txt` | Python dependencies and Chromium (Streamlit Cloud deployment) |

## Run the application locally
    pip install -r requirements.txt
    streamlit run app.py

## Cleaning applied
- Duplicates removed, impossible years set to missing (valid range: 1950 to 2027).
- Price and mileage converted to numbers, numeric columns stored as integers.
- Missing values: year and mileage replaced by the median (0 km for a new vehicle). Missing prices are kept empty.
