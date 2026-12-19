# Source data

The full analysis uses local copies of three uncompressed files. The [SHA-256 manifest](inputs.csv) records the original bytes of all three required inputs. Keep the paths below relative to the checkout root. Preserve line endings.

| Source | Local path | Purpose |
|---|---|---|
| [SIDER](https://sideeffects.embl.de/download/) | `data/raw/sider/drug_names.tsv` | Headerless flat STITCH identifier and drug name |
| SIDER | `data/raw/sider/meddra_all_se.tsv` | Headerless drug–event associations, 309,849 rows |
| [DrugCentral](https://drugcentral.org/download) | `data/raw/drugcentral/drug.target.interaction.tsv` | Headered interaction table. The analysis uses DRUG_NAME, STRUCT_ID and TARGET_NAME |

Use the source providers' terms when obtaining data. Extract compressed TSVs first. The original catalog records timestamps and hashes but does not establish exact upstream release identifiers. Current downloads may differ. The full workflow stops on a missing file or mismatched hash. A newer release calls for a separate analysis with its own manifest and outcomes. The fictional demonstration works without any of these files.


Alternatively set `ADRPREDICT_RAW` to the directory containing the sider and drugcentral folders. The runner only reads those files. See [notices](../THIRD_PARTY_NOTICES.md).
