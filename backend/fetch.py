"""Download the Kaggle dataset into data/raw if it is not there."""
import shutil, kagglehub
from pathlib import Path
raw = Path(__file__).parent / "data/raw"
if not [*raw.glob("*.csv"), *raw.glob("*.xlsx")]:
    for f in Path(kagglehub.dataset_download("mashlyn/online-retail-ii-uci")).rglob("*.csv"):
        shutil.copy(f, raw / f.name); print("Downloaded", f.name)
