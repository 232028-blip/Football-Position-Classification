# Football player analysis — capstone code

An Angular interface reaches a PHP API with account authentication and SQLite result history. PHP proxies prediction requests to a Python research engine.

## Run locally with private research data

Place the separately supplied authorized CSV at `dataset/FIFA_Male_Players_2015_2023.csv`. Run `python dataset/verify.py` to validate its checksum and shape. The dataset and manuscript are deliberately private. Do not commit them to this public repository.

```bash
cp .env.example .env
docker compose up -d --build --wait
docker compose ps
python ops/e2e.py
```

Open http://localhost:4200. Register a disposable account, sign in, and select position prediction or next-edition forecast. Stop the stack with `docker compose down`.

## Free automated testing

The public repository has independent PHP and Angular checks and a combined Docker/Ansible end-to-end workflow. It generates entirely fictional player histories under dataset/ci, trains temporary models using those fixtures, exercises the API and UI, and checks idempotent Ansible execution. Fixture scores and screenshots are software verification only; they do not measure research accuracy. No paid cloud resources or runners are requested. Artifact uploads are disabled to avoid storage billing; job logs record the checks. The private data remains outside the repository.

For a local fixture run:
```bash
python dataset/make_ci_fixture.py
DATASET_DIR=./dataset/ci docker compose up -d --build --wait
python ops/e2e.py
```

## Cloud deployment

The included AWS scripts and template document the intended deployment. They can incur charges on paid AWS accounts. Do not provision unless the AWS account is explicitly verified to be a zero-charge Free account plan and all resources are eligible. The public CI does not deploy to AWS. A public deployment of actual research data requires a private authorized data supply on the host. An alternative provider may require instructor approval.

The repository retains earlier public lab files and their original documentation.
