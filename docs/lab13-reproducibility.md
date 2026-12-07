# Lab 13 reproducibility and deployment

## Research-paper subsection

The semester project combines an Angular browser interface and a Flask API. Its original position-classification workflow retains the FIFA player dataset and fitted position model. The next-edition extension adds a two-stage Random Forest workflow and TreeSHAP explanations. The browser uses the same-origin `/api/` path for both prediction tools. During native development Angular forwards requests to Flask. Under Docker Compose, an Nginx frontend serves the Angular build and forwards requests to Flask over the Compose network. The host publishes the frontend on loopback port 4200 and Flask on loopback port 5000.

The project uses one repository for the source, two Docker build definitions, Compose, and GitHub Actions. The Python 3.12 backend requires trusted local model bundles mounted read-only at runtime. An optional trainer service reads the local FIFA CSV and writes models and metrics. The Docker build contexts exclude the CSV, local dependencies, model bundles, environment files, and Git metadata. The frontend image builds Angular with Node.js 24 and serves the static production build with Nginx.

GitHub Actions runs Python source and forecast checks and Angular tests and build. The separate **Full Stack Docker Build** workflow builds both application images on an Ubuntu runner after a push or pull request. Its result describes container packaging. The held-out model evaluation is reported separately in the research results. GitHub Pages serves the static Angular preview, while the live inference demonstration runs with the local Flask API.

## Verification procedure

1. Follow the native setup in the [README](../README.md). Use **Fill sample player** and **Run local prediction**, then open **Next-edition forecast** and **Load example players**. Verify the browser shows the class and explanations.
2. Stop the native servers and run `docker compose up --build -d --wait` and `docker compose ps`. Confirm Flask is healthy and the frontend is running. Repeat both prediction flows at [localhost:4200](http://localhost:4200).
3. Record the checked source revision and the successful **Full Stack Docker Build** run from [GitHub Actions](https://github.com/232028-blip/Football-Position-Classification/actions/workflows/docker-build.yml).
4. Report any build or integration issues and their resolution alongside the evidence. The original position form needed explicit change detection after HTTP responses so the sample and prediction render under Angular's zoneless change detection. The backend image installs the CPU XGBoost variant on Linux x86-64 and includes the OpenMP runtime.
