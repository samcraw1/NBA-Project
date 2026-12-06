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


input_path = "s3://nba-project-data-506726968427/processed/player_game_stats/"
df = spark.read.option("header", "true").csv(input_path)
df.createOrReplaceTempView("player_game_stats")

games_data = "s3://nba-project-data-506726968427/processed/games/"
games_df =spark.read.option("header", "true").csv(games_data)
games_df.createOrReplaceTempView("games")

teams_data = "s3://nba-project-data-506726968427/raw/teams/teams.csv"
teams_df = spark.read.option("header", "true").csv(teams_data)
teams_df = teams_df.withColumnRenamed("id", "team_id")
teams_df.createOrReplaceTempView("teams")


team_game_points = spark.sql("""
select t.team_id, t.full_name, g.game_id, g.season,  sum(pgs.pts) as team_points
from teams as t
join player_game_stats as pgs on pgs.team_id = t.team_id
join games as g on pgs.game_id = g.game_id 
group by t.team_id, t.full_name, g.season, g.game_id
""")

team_game_points.createOrReplaceTempView("team_game_points")

avg_team_points = spark.sql("""
    select team_id, full_name, season, avg(team_points) as avg_points_per_game
    from team_game_points
    group by team_id, full_name, season
""")

avg_team_points.printSchema()
avg_team_points.show(5, truncate=False)


output_path = "s3://nba-project-data-506726968427/curated/teams_parquet_practice/season_avg_points/"
avg_team_points.write.mode("errorifexists").parquet(output_path)

job.commit()
