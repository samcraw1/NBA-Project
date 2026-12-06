import json
import base64


import boto3
s3 = boto3.client("s3", region_name="us-east-1")

def lambda_handler(event, context):
    records = event["Records"]
    print(f"Received. {len(records)} records")

    processed_events = []

    for record in records:
        payload = base64.b64decode(record["kinesis"]["data"]).decode("utf-8")
        score_event = json.loads(payload)
        print(score_event)
        processed_events.append(score_event)

    first_Sequence = records[0]["kinesis"]["sequenceNumber"]
    last_sequence = records[-1]["kinesis"]["sequenceNumber"]
    s3_key = f"streaming/live-score-updates/{first_Sequence}-{last_sequence}.json"

    try:
        s3.put_object(
            Bucket="nba-project-data-506726968427",
            Key=s3_key,
            Body=json.dumps(processed_events),
        )
        print(f"Successfully uploaded {len(processed_events)} records to s3://nba-project-data-506726968427/{s3_key}")
    except Exception as error:
        print(f"Failed to upload records to S3: {error}")
        raise

    return {"processed": len(records)}


