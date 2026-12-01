# Setup needed

The access blockers from pre-flight are resolved: `gh auth status`, `gh api user`, `kaggle datasets list`, and `.venv/bin/python -m pip check` succeeded. The Git author is configured locally using the GitHub noreply email for account `shwetarahate13` (ID `197975778`). Credentials are stored outside this repository; never add a token or `kaggle.json` here.

## Download the source data

The dataset files and sizes were confirmed with the Kaggle CLI. REES46 source: [eCommerce behavior data from multi category store](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store). Cookie Cats source: [Mobile Games: A/B Testing](https://www.kaggle.com/datasets/yufengsui/mobile-games-ab-testing), which provides `cookie_cats.csv`.

Check free space first. The October and November REES46 CSVs are about 5.7 GB and 9.0 GB respectively before extraction; 19 GiB was free at pre-flight. Download and extract one at a time, check that the CSV was created, then delete its downloaded archive to preserve working space:

```sh
mkdir -p data/raw
kaggle datasets download -d mkechinov/ecommerce-behavior-data-from-multi-category-store -f 2019-Oct.csv --unzip -p data/raw
kaggle datasets download -d mkechinov/ecommerce-behavior-data-from-multi-category-store -f 2019-Nov.csv --unzip -p data/raw
kaggle datasets download -d yufengsui/mobile-games-ab-testing -f cookie_cats.csv --unzip -p data/raw
```

The pipeline will use both REES46 months if they fit with working space. If they do not, use October only and document the reduced date coverage. All files under `data/` are ignored by Git.
