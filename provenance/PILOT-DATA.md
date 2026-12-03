# Optional public pilot fixtures

Both files were obtained from the Rdatasets mirrors of base R and are omitted from this export. Rdatasets describes its own code and copied R documentation separately and reports that it could not determine definitive redistribution terms for the underlying numeric datasets. Original base R documentation credits the sleep study to Cushny and Peebles and the example to Student. The PlantGrowth documentation credits the source to Dobson's *An Introduction to Statistical Modelling*. [Rdatasets license discussion](https://github.com/vincentarelbundock/Rdatasets#license)

| Dataset | Original documentation | Source CSV | Archived SHA-256 |
| --- | --- | --- | --- |
| PlantGrowth | [Base R](https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/PlantGrowth.html) | [Rdatasets CSV](https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/master/csv/datasets/PlantGrowth.csv) | `d1738e182d566ed045ce9a492671fc8f793ea33f42aaaa5b499b18e9438ee7fc` |
| sleep | [Base R](https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/sleep.html) | [Rdatasets CSV](https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/master/csv/datasets/sleep.csv) | `5563ff4da6cf477df91551d9455f905dd0090cd82948fca985eda8a5440e548f` |

Run `.venv/bin/python fetch_optional_pilot_data.py` for private retrieval and verification. This downloads the files into ignored `data/public/` and does not use any API key. If upstream bytes have changed, the helper stops. Neither dataset is needed to reproduce the main findings.
