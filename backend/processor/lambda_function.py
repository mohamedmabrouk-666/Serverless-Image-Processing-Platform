import os
import urllib.parse
import boto3
from PIL import Image
from io import BytesIO

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")

TABLE = dynamodb.Table(os.environ["TABLE_NAME"])
PROCESSED_PREFIX = "processed/"


def lambda_handler(event, context):
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])

        # Only process objects uploaded under original/
        if not key.startswith("original/"):
            continue

        image_id = key.split("/", 1)[1].split("-", 1)[0]

        obj = s3.get_object(Bucket=bucket, Key=key)
        source = Image.open(BytesIO(obj["Body"].read())).convert("RGB")

        source.thumbnail((1200, 1200))

        output = BytesIO()
        source.save(output, format="JPEG", quality=85)
        output.seek(0)

        processed_key = f"{PROCESSED_PREFIX}{image_id}.jpg"

        s3.put_object(
            Bucket=bucket,
            Key=processed_key,
            Body=output.getvalue(),
            ContentType="image/jpeg",
        )

        TABLE.update_item(
            Key={"image_id": image_id},
            UpdateExpression="SET #s = :s, processed_key = :p",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={
                ":s": "PROCESSED",
                ":p": processed_key,
            },
        )

    return {"statusCode": 200, "message": "Processing completed"}
