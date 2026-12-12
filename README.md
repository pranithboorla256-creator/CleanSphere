[Mall_Customers.csv](https://github.com/user-attachments/files/36265732/Mall_Customers.csv)[Mall_Customers.csv](https://github.com/user-attachments/files/36265723/Mall_Customers.csv)

CleanSphere – Data Cleaning and Preprocessing System
Author: Pranith Boorla
Internship: Elevate Labs – Data Analyst Internship
Task: Task 1 – Data Cleaning and Preprocessing

1. Project overview
CleanSphere is a modular Python application built with Streamlit and Pandas. It helps users upload tabular datasets, inspect data quality, apply selected cleaning operations, validate the working dataset, and export cleaned data and reports.

The application keeps the original uploaded dataset separate from the working copy. Cleaning operations are user-triggered, recorded in an operation log, and the latest operation can be undone.

2. Tools and technologies
- Python
- Streamlit
- Pandas and NumPy
- Matplotlib / Plotly
- OpenPyXL and xlrd
- Pytest

3. Step-by-step project workflow

Step 1 – Upload a dataset

<img width="1917" height="1030" alt="Screenshot 2026-12-12 223335" src="https://github.com/user-attachments/assets/a1e481cf-e7c6-42ad-a82e-93fa11c690a5" />

Upload a CSV or supported Excel file through the Dataset Upload section. The application reads the file and displays its dimensions. The original upload is preserved separately from the working copy.

Step 2 – Inspect the dataset

<img width="1917" height="1035" alt="Screenshot 2026-12-12 223521" src="https://github.com/user-attachments/assets/4a61dc5d-fc5e-4615-bb2b-1841118ab0fe" />

Use Data Overview to review the dataset before cleaning. It displays row and column counts, missing-value counts and percentages, duplicate counts, column data types, unique-value counts, numerical statistics, and a dataset preview.

Step 3 – Handle missing values

<img width="1911" height="1015" alt="Screenshot 2026-12-12 223543" src="https://github.com/user-attachments/assets/15f8cf27-e0a7-436a-9e81-2f9e4daaef91" />

The Missing Value Handling section reports missing-value counts and percentages by column. It provides cleaning choices where missing values are present. The uploaded Mall Customer Segmentation sample contains no missing values, so the screenshot shows that none were found.

Step 4 – Standardize text values

<img width="1917" height="1026" alt="Screenshot 2026-12-12 223601" src="https://github.com/user-attachments/assets/70c0a590-f18f-4867-a4d2-0215851a7ca9" />

Use Text Standardization to select text columns, choose capitalization behavior, normalize common gender values, and define custom replacements. Review the before-and-after preview before applying the operation.

Step 5 – Standardize dates

<img width="1917" height="1007" alt="Screenshot 2026-12-12 223623" src="https://github.com/user-attachments/assets/8d6b13d3-4563-4777-b7a1-af15468e1f42" />

Use Date Standardization to select a date column, specify the input format and output display format, and choose how invalid values should be handled. Ambiguous dates are not automatically guessed.

Step 6 – Validate data quality

<img width="1917" height="986" alt="Screenshot 2026-12-12 223804" src="https://github.com/user-attachments/assets/3f49f354-d861-49b7-87a7-53019be64dcc" />

Run Data Validation to check data quality conditions such as missing values, duplicate rows, column names, empty rows and columns, and numeric validity. The validation view summarizes passed checks, failures, warnings, and details.

Step 7 – Review the cleaning report

<img width="1917" height="1022" alt="Screenshot 2026-12-12 223814" src="https://github.com/user-attachments/assets/d7f85deb-b055-4a22-af88-afbc3a45ee4c" />

The Cleaning Reports section provides a report preview with the original and final dataset dimensions, remaining missing values and duplicates, cleaning-operation totals, and validation results.

Step 8 – Export the results

<img width="1912" height="1030" alt="Screenshot 2026-12-12 223834" src="https://github.com/user-attachments/assets/365646d6-376b-45e7-b40e-9444928a9911" />

Use the Download Center to export the working dataset as CSV or Excel and download the cleaning report as TXT or PDF, along with the cleaning operation log as CSV.

4. Main application features
1. CSV and Excel dataset upload.
2. Data overview and quality inspection.
3. Missing-value detection and handling.
4. Duplicate-record detection and removal.
5. Text standardization and custom replacements.
6. Date standardization with explicit input formats.
7. Column-name cleaning.
8. Data-type conversion.
9. Data validation.
10. Cleaning reports and dataset exports.
11. Cleaning operation history and latest-operation undo.
12. Original dataset preservation.

5. Dataset
The project was demonstrated using the Mall Customer Segmentation dataset from Kaggle. It includes customer ID, gender, age, annual income, and spending score.
Dataset that i took from kaggle.

[Mall_Customers.csv](https://github.com/user-attachments/files/36265742/Mall_Customers.csv)



The supplied sample has 200 rows and 5 columns. It contains no missing values or duplicate rows, as shown in the Data Overview and Missing Value Handling screenshots. Separate test data with deliberately introduced data-quality issues should be used to exercise cleaning operations that the original sample does not contain.

6. Installation and execution
Clone the repository and open its project directory:
git clone https://github.com/pranithboorla256-creator/CleanSphere.git
cd CleanSphere
Create and activate a virtual environment (Windows PowerShell):
python -m venv .venv
.venv\Scripts\Activate.ps1
Install dependencies:
python -m pip install -r requirements.txt
Run the application:
python -m streamlit run app.py
Open the local URL shown in the terminal, usually http://localhost:8501.

7. Automated tests
Run the test suite:
python -m pytest
At the time of the reported test run, 18 automated tests passed and 0 failed. The suite covered cleaning functions, upload/export paths, data preservation, before-and-after results, and undo behavior. The reported Streamlit route tests used simulated controls; live browser verification and testing with a real legacy .xls file were not confirmed in that report.

8. Project outcome
CleanSphere demonstrates a modular workflow for inspecting, cleaning, validating, and exporting tabular data using Python. It separates individual cleaning tasks into reusable modules and provides a Streamlit interface for users to control and review data-cleaning operations.
9. Author
Pranith Boorla

Elevate Labs – Data Analyst Internship
