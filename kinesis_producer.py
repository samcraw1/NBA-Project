import boto3
import json

kinesis = boto3.client("kinesis", region_name="us-east-1")


event = {
    "game_id": "0022600001",
    "home_team": "BOS",
    "home_score": 52,
    "away_team": "NYK",
    "away_score": 48,
    "timestamp": "2026-11-28T20:15:00Z",
}


try:
    response = kinesis.put_record(
        StreamName="nba-live-app",
        Data=json.dumps(event).encode("utf-8"),
        PartitionKey=event["game_id"]
    )
    print(f"Successfully published event {event['game_id']} to Kinesis "
          f"(SequenceNumber: {response['SequenceNumber']})")
except Exception as error:
    print(f"Failed to publish event to Kinesis: {error}")
