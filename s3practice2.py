import boto3


s3 = boto3.client("s3")


file = "glue-job-2.py"
bucket = "nba-project-data-506726968427"



s3.upload_file(
    Filename= file,
    Bucket= bucket,
    Key= "scripts/glue-job-2.py"
)


