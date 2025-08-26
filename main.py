import pandas as pd
from pathlib import Path
import json

# --- load config ---
with open("config.json", "r", encoding="utf-8") as f:
    cfg = json.load(f)

in_path  = Path(cfg["in_path"])
in_sheet = cfg.get("in_sheet", "Data")
out_path = Path(cfg["out_path"])

# --- load ---
if in_path.suffix.lower() == ".csv":
    df = pd.read_csv(in_path)
else:
    df = pd.read_excel(in_path, sheet_name=in_sheet)

# order each duplicate group
df["slot"] = df.groupby("System_ID").cumcount() + 1

# wide pivots
urls = df.pivot(index="System_ID", columns="slot", values="URL").rename(
    columns=lambda n: f"ExternalFileField{int(n)}"
)
cats = df.pivot(index="System_ID", columns="slot", values="Category").rename(
    columns=lambda n: f"Category{int(n)}"
)

wide = pd.concat([cats, urls], axis=1)      # both present; merge by index
wide.insert(0, "SystemID", "id\\" + wide.index.astype(str))

# order: Category1, ExternalFileField1, Category2, ExternalFileField2, ...
slots = sorted(
    {int(c.replace("Category","")) for c in wide.columns if c.startswith("Category")}
    | {int(c.replace("ExternalFileField","")) for c in wide.columns if c.startswith("ExternalFileField")}
)
ordered_cols = ["SystemID"] + [f"Category{s}" for s in slots] + [f"ExternalFileField{s}" for s in slots]
# interleave CategoryN + ExternalFileFieldN
ordered_cols = ["SystemID"] + [x for s in slots for x in (f"Category{s}", f"ExternalFileField{s}")]
wide = wide.reindex(columns=ordered_cols).sort_index()
wide = wide.fillna("")

with pd.ExcelWriter(out_path, engine="xlsxwriter") as xw:
    wide.to_excel(xw, sheet_name="Output", index=False)
print(f"Wrote {out_path}")
