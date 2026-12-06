import boto3
from botocore.exceptions import ClientError



s3 = boto3.client("s3")


bucket = "nba-project-data-506726968427"


file_path = "/Users/sam/NBA-Project/team_season_avg_glue_job.py"
s3_object_key = "scripts/glue/team_season_avg_glue_job.py"

try:

    s3.upload_file(  
        Filename = file_path,
        Bucket = bucket,
        Key = s3_object_key,
    )
    print(f"Uploaded to s3://{bucket}/{s3_object_key}")
except ClientError as e:
    print(f"upload failed: {e}")









###files = [
   ## (f"season_exports/games_{season}.csv", f"raw/games_{season}.csv"),
    ##(f"processed/games_{season}.csv", f"processed/games_{season}/games_{season}.csv"),
    ##("processed/games.csv", f"processed/games/games_{season}.csv"),
    ##("processed/player_game_stats.csv", f"processed/player_game_stats/player_game_stats_{season}.csv"),
##]
