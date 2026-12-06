import sys

from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from pyspark.sql.functions import col


# AWS credentials do not belong in this script. When Glue runs the job, it
# supplies temporary credentials from the job's IAM execution role.
args = getResolvedOptions(sys.argv, ["JOB_NAME"])
sc = SparkContext.getOrCreate()
glue_context = GlueContext(sc)
spark = glue_context.spark_session

job = Job(glue_context)
job.init(args["JOB_NAME"], args)

# Read the teams CSV from S3. The header row provides the DataFrame column names.
input_path = "s3://nba-project-data-506726968427/raw/teams/teams.csv"
df = spark.read.option("header", "true").csv(input_path)

# The CSV reader starts with strings. Convert the team ID and founding year to
# numeric types, and name the ID to match the database's teams table.
teams_df = (
    df.withColumn("team_id", col("id").cast("long"))
    .withColumn("year_founded", col("year_founded").cast("int"))
    .drop("id")
)

# Check that each row has the key fields needed by the teams table.
missing_keys = teams_df.filter(
    col("team_id").isNull() | col("full_name").isNull()
).count()

if missing_keys > 0:
    raise ValueError(f"Found {missing_keys} teams with a missing ID or name")

# Inspect the resulting schema and a few records in the Glue logs.
teams_df.printSchema()
teams_df.show(5, truncate=False)

# Write Parquet separately from the CSV source. This fails instead of replacing
# an existing practice output.
output_path = "s3://nba-project-data-506726968427/curated/teams_parquet_practice/"
teams_df.write.mode("errorifexists").parquet(output_path)

job.commit()
