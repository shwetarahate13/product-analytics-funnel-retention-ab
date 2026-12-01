# Setup needed

The access blockers from pre-flight are resolved: `gh auth status`, `gh api user`, `kaggle datasets list`, and `.venv/bin/python -m pip check` succeeded. The Git author is configured locally using the GitHub noreply email for account `shwetarahate13` (ID `197975778`). Credentials are stored outside this repository; never add a token or `kaggle.json` here.

## Download the source data

The dataset files and sizes were confirmed with the Kaggle CLI. REES46 source: [eCommerce behavior data from multi category store](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store). Cookie Cats source: [Mobile Games: A/B Testing](https://www.kaggle.com/datasets/yufengsui/mobile-games-ab-testing), which provides `cookie_cats.csv`.

Check free space first. The October and November REES46 CSVs are about 5.7 GB and 9.0 GB respectively. Download and extract one at a time. In this environment, the Kaggle CLI removed each ZIP after extraction; if a ZIP remains, verify the extracted CSV size before removing it:

```sh
mkdir -p data/raw
kaggle datasets download -d mkechinov/ecommerce-behavior-data-from-multi-category-store -f 2019-Oct.csv --unzip -p data/raw
kaggle datasets download -d mkechinov/ecommerce-behavior-data-from-multi-category-store -f 2019-Nov.csv --unzip -p data/raw
kaggle datasets download -d yufengsui/mobile-games-ab-testing -f cookie_cats.csv --unzip -p data/raw
```

Both months were downloaded and used for the current analysis. If there is not enough space for both inputs plus DuckDB working files, use October only and document the reduced date coverage. All files under `data/` are ignored by Git.
