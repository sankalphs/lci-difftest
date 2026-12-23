import polars as pl

pl.read_csv("data/train.csv").with_columns((pl.col("x") * pl.col("z")).alias("xz")).write_csv("work/features.csv")
