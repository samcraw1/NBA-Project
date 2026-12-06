import boto3


kinesis = boto3.client("kinesis", "us-east-1")


kinesis.create_stream(
    StreamName="lnba-live-app",
    ShardCount=1
)

