# PUET-PA

## Run the app

From the project directory, create and activate a virtual environment, then
install Flask:

```bash
cd PUET-PA
python -m venv .venv
source .venv/bin/activate
python -m pip install Flask
```

On Windows PowerShell, activate the environment with:

```powershell
.venv\Scripts\Activate.ps1
```

Start the app:

```bash
python app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser. The app
creates `contacts.db` if it does not already exist.

## JSON import and export

Use the import form on the contacts page to upload a JSON file containing an
array of contacts. Each contact must have non-empty `name` and `phone` fields;
`email` is optional. Imported contacts are appended to the current list.

Use **Завантажити контакти у JSON** to download the current contacts as a JSON
file. Example import files are available in `tests/test_1.json` and
`tests/test_2.json`.
