import sys

from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from pyspark.sql.functions import col


args = getResolvedOptions(sys.argv, ["JOB_NAME"])
sc = SparkContext.getOrCreate()
glue_context = GlueContext(sc)
spark = glue_context.spark_session

job = Job(glue_context)
job.init(args["JOB_NAME"], args)

input_path = "s3://nba-project-data-506726968427/processed/games/games.csv"
df = spark.read.option("header", "true").csv(input_path)

games_df = df.withColumn("game_date", col("game_date").cast("date"))

missing_keys = games_df.filter(
    col("game_id").isNull()
    | col("game_date").isNull()
    | col("season").isNull()
).count()

if missing_keys > 0:
    raise ValueError(f"Found {missing_keys} games with missing required values")

games_df.printSchema()
games_df.show(5, truncate=False)

output_path = "s3://nba-project-data-506726968427/curated/games_parquet_practice/"
games_df.write.mode("errorifexists").parquet(output_path)

job.commit()
