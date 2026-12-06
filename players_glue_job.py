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


input_path = "s3://nba-project-data-506726968427/raw/players/players.csv"
df = spark.read.option("header", "true").csv(input_path)

df.createOrReplaceTempView("players")

stats_path = "s3://nba-project-data-506726968427/processed/player_game_stats/"
stats_df = spark.read.option("header", "true").csv(stats_path)
stats_df.createOrReplaceTempView("player_game_stats")


games_path = "s3://nba-project-data-506726968427/processed/games/"
games_df = spark.read.option("header", "true").csv(games_path)
games_df.createOrReplaceTempView("games")

players_df = df.withColumn("is_active", col("is_active").cast("boolean"))



avg_points = spark.sql("""
                select p.id,
                    g.season,
                    avg(cast(pgs.pts as double)) as avg_points
            from players as p
            join player_game_stats as pgs 
                on pgs.player_id = p.id
            join games as g 
                on g.game_id = pgs.game_id
            where g.season = '2026-27'
            group by p.id, g.season
""")

players_df = players_df.join(avg_points, on="id", how="left")

invalid_rows = players_df.filter(
    col("id").isNull()
    | col("full_name").isNull()
    | col("is_active").isNull()
).count()

if invalid_rows > 0:
    raise ValueError(f"Found {invalid_rows} players with missing or invalid required values")


players_df.printSchema()
players_df.show(5, truncate=False)

output_path = "s3://nba-project-data-506726968427/curated/players_parquet_practice/season_averages_2026-27/"
players_df.write.mode("errorifexists").parquet(output_path)

job.commit()
