# Where the catalog comes from

`catalog.csv` is a copy from `pipelines/TASK_002_nutrition_catalog/04_Output/S01_build_catalog/` at commit
`57e43bd`; regenerate it there (`03_Src/S00_runall.sh`), never edit the numbers here.
All values are per 100 g from USDA FoodData Central, SR Legacy, April 2018 (public domain); each row names its
USDA id. Carbohydrates are without fibre. Rows a Mate adds later carry their own source in the last column.
