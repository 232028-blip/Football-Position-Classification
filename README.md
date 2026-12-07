# Football player analysis

This project uses Stefano Leone's [FIFA 23 complete player dataset](https://www.kaggle.com/datasets/stefanoleone992/fifa-23-complete-player-dataset) to classify positions and forecast next-edition outcomes. The original position classifier uses 41 numeric inputs. The forecast first predicts record availability, then classifies Overall change as Rise, Similar, or Fall and explains the result with TreeSHAP.

## Prepare the models

Place the project CSV at `data/FIFA_Male_Players_2015_2023.csv`. Use Python 3.12 and Node.js 24 for the native setup. From the repository root in PowerShell:

```powershell
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
& .\.venv\Scripts\python.exe football_position_classification.py --experiment baseline
& .\.venv\Scripts\python.exe -m backend.train_forecast --sensitivity
```

Training writes the trusted local bundles into `backend/models/`. The original model can reuse a compatible bundle from the earlier lab. The full CSV and model bundles are excluded from Git and Docker images.

## Run the native application

Run `& .\.venv\Scripts\python.exe backend/app.py` in one PowerShell terminal at the root. In a second terminal:

```powershell
cd frontend
npm ci
npm start -- --proxy-config proxy.conf.json
```

Open [the Angular app](http://localhost:4200). Fill the sample and run a position prediction, or open **Next-edition forecast** and load the examples. Search also accepts player name or ID and a starting edition.

## Run with Docker Compose

With the dataset available, the optional trainer can generate the same files from Docker:

```powershell
docker compose --profile training run --build --rm trainer
docker compose --profile training run --rm trainer python -m backend.train_forecast --sensitivity
```

After releasing ports 4200 and 5000 from the native run:

```powershell
docker compose up --build -d --wait
docker compose ps
```

Open [the app](http://localhost:4200). Nginx serves Angular and proxies browser requests under `/api/` to Flask. Run `docker compose down` to stop the stack. GitHub Actions builds both images and runs source and frontend checks. The existing GitHub Pages site provides a static preview of the interface.

- [Lab 13 reproducibility and deployment](docs/lab13-reproducibility.md)
- [Next-edition research method and results](docs/next-edition-research.md)
- [Original position classification technical report](docs/technical_report.md)
