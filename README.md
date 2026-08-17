# Serverless Image Processing Platform Project

## Goal

The Project allows a user to upload an image to S3 using curl from terminal. The project requests a secure S3 presigned URL through API Gateway and Lambda. The curl uploads the image directly to S3. An S3 event triggers a second Lambda function, which resizes the image and stores the processed copy back in S3. Metadata is stored in DynamoDB.

## Architecture
The project follows a this architecture:

![AWS Architecture](architecture.jpg)

---
and this architecture also:

```text
   User
    |
    v
   Client
(Postman / curl)
       │
       ▼
 API Gateway
       │
       ▼
 Lambda (API)
       │
       ├──────────────► DynamoDB
       │
       ▼
 Presigned URL
       │
       ▼
Client
       │
       │ Upload directly
       ▼
S3 / original/
       │
       │ Object Created
       ▼
Lambda (Processor)
       │
       ▼
Pillow
       │
       ▼
S3 / processed/
```
---
## S3 layout

```text
original/
processed/
```

The processor only handles objects under `original/`, preventing a recursive trigger when Lambda writes to `processed/`.

---
# steps to create this project on AWS
## Lambda functions

### 1. API Lambda

Handles API Gateway requests, creates presigned URLs, reads DynamoDB metadata and deletes objects.

### 2. Processor Lambda

Triggered by S3 ObjectCreated events. It:

1. Reads the uploaded image form `original/` floder in S3 bucket.
2. Resizes it to a maximum dimension of 1200px.
3. Converts it to JPEG.
4. Writes it to `processed/` in same S3.
5. Updates DynamoDB status to `PROCESSED`.

## IAM permissions

create IAM role called **my-role-for-api-lambda**
and it has these permissions to be able access S3:

- `dynamodb:PutItem`
- `dynamodb:GetItem`
- `dynamodb:Scan`
- `dynamodb:DeleteItem`
- `s3:GetObject`
- `s3:PutObject`
- `s3:DeleteObject`

create IAM role called **my-role-for-processed-lambda**
and it has these permissions to be able access S3:

- `s3:GetObject`
- `s3:PutObject`
- `dynamodb:UpdateItem`

## Deployment outline for this project

### 1. Create S3 bucket

Create one bucket by name :
```
my-bucket-for-lambda-function-301
```
**You can choose any name but we use in future**

and Enable Block Public Access.

### 2. Create DynamoDB

Table:

```text
my-table-for-lambda
```

Partition key:

```text
image_id (String)
```

### 3. Create API Lambda

name :
```text
my-function-lambda
```
**You can choose any name**

Runtime:

```text
Python 3.12
```

add Environment variables:

```text
IMAGE_BUCKET=my-bucket-for-lambda-function-301   
TABLE_NAME=my-table-for-lambda
```
**Choose what you called**

choose the IAM role that we created **my-role-for-api-lambda**
permissions.

and copy the code in this file
```
backend/api/lambda_function.py
```
 and put with **my-function-lambda**
 then deploy it 

then **test** it and put this in **Event JSON**
```
{
  "requestContext": {
    "http": {
      "method": "POST"
    }
  },
  "body": "{\"filename\":\"test.jpg\",\"content_type\":\"image/jpeg\"}"
}
```
after this you will get **presigned_url** that you can use it to upload images into S3
it like this
```
https://my-bucket-for-lambda-function-301.s3.amazonaws.com/original/94567808-7a22-421d-bae6-072d4ba9dc6e-test.jpg?AWSAccessKeyId=ASIA3Q2XWND6I7BKW2XL&Signature=HucUK3nU0%2FN5fhqfxeInRgYXeiI%3D&content-type=image%2Fjpeg&x-amz-security-token=IQoJb3JpZ2luX2VjEHwaCXVzLWVhc3QtMSJHMEUCIHgmRLaP7ljPxAispfpJ%2FlGQrrwPQ5mXbYrX5LZ6bQFeAiEA%2B6pQqyz%2BO10hWGC%2Fy67%2Bm%2BYpzwMevjiuBCliKD5pKQUq7wMIRRAAGgw3OTIwNjg1MTYwOTIiDEMXpL%2BIV2d3cvbTQirMA0fZHVyZXjy0hjUnmv7%2F8xlFodFEia2xvmCRzIEL8%2Fn%2FXSh35ltOScaW8c155ot6IecccSDHEqbNbUuOVlpR0TxuWbMUVkPvXiKHlPfccc0FWQUmebLsz832xF3TPniMNXTUp0r3pDXnvzjNplzvaYvEhrUAarfhd7sADug4tWuay4RoYw%2FNQomLPQfVzDsMkYrk00wRtTOjouYuWqZc3vtHYzzmnZkJLmhgxAcWF6Ov4MWjXd8P2dplpxYwjB69ByQhvMZQe5ML1C7%2B7gU5kbrG6d%2FTnrSSQZ%2BlDHr0U5kdPiGhn5w2fgRq%2B5ZHIu0cjLlLipFovLa69YeEm%2BVEDvGzadvpHx8Z3b2vphU3tJeGB9uf27qabdsMwI%2BEGSYdN00ufIi9alP7ksgyCcA4s2CrmDsla4WJ7IWE5K2pOVn8xYJ%2FGJupFqn5wKbV066zpdWMwZnn%2ByNE7SOuf1GeZ7g9nfI7FtKHZejIlPd9B0C%2FqrfS787dh7Zs6da1DpsWiPAUsiNXFvvIIg5JOQhkUpAwrVisd%2BCseRIRJqa6HqwyS989EA4nKU6BlmMMznNQOqrWfu69Wa%2BGDqcjwcaqhQx785ZU6cV5XOG1fWQwxt%2BL1AY6oQGX7XMBVceHVFkI6sYPtR7%2BdmmGWF4%2FrgL%2BK9xqZJrBA4ztteK4Wq9jhFwumoRXfLWx2e%2B63qnzN2iTttOzw3w1YOn5gAOmPSExRRB0IqDRA6CTf19ia5YWoeVwXXAmX5HBgFKDrVsGvaab3cErHuy09fUO9PHbnR%2BelR0t9jXShPTlHVirIHHo0XC0Pvc9UTtEOpWWdayjLikfDRBmQbqlfQ%3D%3D&Expires=1786966859
```
---
### 4. Create Processor Lambda

name :
```text
project4-image-processor
```
**You can choose any name**

Runtime:

```text
Python 3.12
```

add Environment variables:

```text
IMAGE_BUCKET=my-bucket-for-lambda-function-301   
TABLE_NAME=my-table-for-lambda
```
**Choose what you called**

choose the IAM role that we created **my-role-for-porcessed-lambda**
permissions.

and copy the code in this file
```
backend/processor/lambda_function.py
```
 and put with **project4-image-processor**
 then deploy it 

### 5. create layer 
create layer to upload this **pillow** for our **my-layer-for-pillow**

name it:
```
my-layer-for-pillow
```
then upload this to it
```
pillow-layer/pillow-layer.zip
```
then attach this layer for our **project4-image-processor**
from project4-image-processor page



### 6.Configure S3 Event Notification

Configure the bucket to trigger Processor Lambda for:

```text
name: my-event-for-lambda
Prefix: original/
Event types: Object creation
Destination: project4-image-processor
```


### 6. Create API Gateway

Create HTTP routes:

```text
POST /
GET /
GET /{id}
DELETE /{id}
```

Integrate the routes with the API Lambda.

Enable CORS for the frontend origin during development.


### 8. Test

Upload image from your terminal with this commad:
```
curl -X PUT \
  -T "image.jpg" \
  -H "Content-Type: image/jpeg" \
  "YOUR_PRESIGNED_URL"
```
this flow will happend after this uploading
```text
Browser
  -> API Gateway
  -> API Lambda
  -> presigned URL
  -> S3/original
  -> S3 Event
  -> Processor Lambda
  -> S3/processed
  -> DynamoDB status = PROCESSED
```


## Repository structure

```text
project_4_serverless_image_platform/
├── backend/
│   ├── api/
│   │   └── lambda_function.py
│   └── processor/
│       ├── lambda_function.py
│  
├── pillow-layer
│   ├── pillow-layer.zip
|
├── architecture.png
├── .gitignore
└── README.md
```
