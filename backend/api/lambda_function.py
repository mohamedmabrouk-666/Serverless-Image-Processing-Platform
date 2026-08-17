import os
import json
import uuid
from datetime import datetime, timezone

import boto3

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")

BUCKET = os.environ["BUCKET_NAME"]
TABLE = dynamodb.Table(os.environ["TABLE_NAME"])
UPLOAD_PREFIX = "original/"
PROCESSED_PREFIX = "processed/"


def response(status, body):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS",
        },
        "body": json.dumps(body, default=str),
    }


def lambda_handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method")
    path_params = event.get("pathParameters") or {}

    if method == "OPTIONS":
        return response(204, {})

    if method == "POST":
        body = json.loads(event.get("body") or "{}")
        filename = body.get("filename", "image")
        content_type = body.get("content_type", "application/octet-stream")

        image_id = str(uuid.uuid4())
        key = f"{UPLOAD_PREFIX}{image_id}-{os.path.basename(filename)}"

        upload_url = s3.generate_presigned_url(
            "put_object",
            Params={"Bucket": BUCKET, "Key": key, "ContentType": content_type},
            ExpiresIn=900,
        )

        TABLE.put_item(Item={
            "image_id": image_id,
            "filename": os.path.basename(filename),
            "original_key": key,
            "status": "PENDING",
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

        return response(201, {
            "image_id": image_id,
            "upload_url": upload_url,
            "key": key,
        })

    if method == "GET" and not path_params.get("id"):
        items = TABLE.scan().get("Items", [])
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return response(200, items)

    if method == "GET" and path_params.get("id"):
        item = TABLE.get_item(Key={"image_id": path_params["id"]}).get("Item")
        if not item:
            return response(404, {"error": "Image not found"})
        if item.get("processed_key"):
            item["download_url"] = s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": BUCKET, "Key": item["processed_key"]},
                ExpiresIn=900,
            )
        return response(200, item)

    if method == "DELETE" and path_params.get("id"):
        image_id = path_params["id"]
        item = TABLE.get_item(Key={"image_id": image_id}).get("Item")
        if not item:
            return response(404, {"error": "Image not found"})

        for key_name in ("original_key", "processed_key"):
            key = item.get(key_name)
            if key:
                s3.delete_object(Bucket=BUCKET, Key=key)

        TABLE.delete_item(Key={"image_id": image_id})
        return response(200, {"message": "Image deleted"})

    return response(404, {"error": "Route not found"})
