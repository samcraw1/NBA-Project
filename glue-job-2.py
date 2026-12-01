import sys
from awsglue.utils import getResolvedOptions
from awsglue.context import GlueContext
from awsglue.job import Job
from pyspark.context import SparkContext
from pyspark.sql import functions as F


args = getResolvedOptions(sys.argv, ["JOB_NAME"])
sc = SparkContext()
glue = GlueContext(sc)
spark = glue.spark_session
job = Job(glue)
job.init(args["JOB_NAME"], args)


BUCKET ="nba-project-data-506726968427"


df = spark.read.csv(f"s3://{BUCKET}/processed/player_game_stats/", header=True, inferSchema=True)
out = df.select("game_date", "player_id", "team_id", "pts", "reb", "ast")

out.write.mode("overwrite").parquet(f"s3://{BUCKET}/curated/player_stats_parquet")

out.printSchema()
out.show(5)



job.commit()