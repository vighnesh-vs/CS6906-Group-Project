# Healthcare Medical Image Management System
### Cloud Database Project — AWS Implementation

This is our cloud database project for [Course Name]. I built a cloud-based medical image management system on AWS that lets you upload, store, search, and automatically classify medical images (like chest X-rays) using real AI through Amazon SageMaker. The whole thing runs serverlessly — no dedicated servers, just AWS managed services.

---

## What the System Does

- Upload medical images and store them securely in AWS S3
- Save patient metadata (scan type, body part, date, etc.) in Amazon DynamoDB
- Search all images for a specific patient
- Run real-time AI classification (Normal vs Abnormal) using a SageMaker ResNet-50 model
- Authenticate users with Amazon Cognito (login/signup screen)
- Everything is protected with IAM roles, encryption, and HTTPS

---

## AWS Services Used

| Service | What I Used It For |
|---|---|
| Amazon S3 | Storing medical images + hosting the frontend |
| Amazon DynamoDB | NoSQL database for image metadata |
| AWS Lambda (Python) | Backend functions for all API operations |
| Amazon API Gateway | REST API endpoints |
| Amazon SageMaker | Real-time ML image classification |
| AWS IAM | Access control between services |
| Amazon Cognito | User login and authentication |
| AWS CloudTrail | Audit logging |

---

## Project Structure

```
├── lambdas/
│   ├── uploadImage.py          # Upload image to S3 + save metadata to DynamoDB
│   ├── getPatientImages.py     # Query all images for a patient from DynamoDB
│   ├── classifyImage.py        # Invoke SageMaker endpoint for AI classification
│   └── deleteImage.py          # Delete image from S3 and DynamoDB
│
├── front end/
│   └── index.html              # Complete single-page web app (login + dashboard)
│
└── README.md
```

---

## Prerequisites

Before deploying, you need:

- An AWS account (free tier works fine for this project)
- Basic familiarity with the AWS Console
- A Kaggle account to download the test dataset (optional but recommended)

---

## Deployment Steps

Follow these steps in order.

### Step 1 — Set Up IAM Roles

1. Go to **IAM → Roles → Create Role**
2. Create **LambdaExecutionRole** with these policies attached:
   - `AmazonS3FullAccess`
   - `AmazonDynamoDBFullAccess`
   - `CloudWatchLogsFullAccess`
   - `AmazonSageMakerFullAccess`
3. Create **SageMakerRole** with:
   - `AmazonSageMakerFullAccess`
   - `AmazonS3FullAccess`

---

### Step 2 — Create S3 Buckets

**Images bucket** (stores medical images):
1. Go to S3 → Create bucket
2. Name it something like `medical-images-yourname`
3. Block ALL public access ✅
4. Enable server-side encryption → **SSE-S3**
5. Enable versioning

**Frontend bucket** (hosts the website):
1. Create another bucket named `medical-images-frontend-yourname`
2. Uncheck "Block all public access"
3. Go to Properties → Static website hosting → Enable
4. Set Index document to `index.html`
5. Add this bucket policy (replace the bucket name):

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": "*",
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::medical-images-frontend-yourname/*"
  }]
}
```

---

### Step 3 — Create DynamoDB Table

1. Go to **DynamoDB → Create table**
2. Table name: `MedicalImages`
3. Partition key: `patient_id` (String)
4. Sort key: `image_id` (String)
5. Table settings: **On-demand** capacity mode

---

### Step 4 — Deploy Lambda Functions

For each of the 4 files in the `lambdas/` folder:

1. Go to **Lambda → Create function → Author from scratch**
2. Runtime: **Python 3.11**
3. Execution role: **LambdaExecutionRole**
4. Paste the code from the `.py` file and click **Deploy**

> **Important:** Update the `BUCKET` variable in `uploadImage.py` and `deleteImage.py` to your actual S3 bucket name. Update `BUCKET` and `ENDPOINT` in `classifyImage.py` as well.

**Extra config for classifyImage only:**
- Configuration → General → Memory: **512 MB**, Timeout: **30 seconds**
- Add these Lambda layers (Layers → Add a layer → Specify an ARN):
  - Pillow: `arn:aws:lambda:us-east-2:770693421928:layer:Klayers-p311-Pillow:9`
  - NumPy: get latest ARN from `https://api.klayers.cloud/api/v2/p3.11/layers/latest/us-east-2/json` (search for "numpy")

---

### Step 5 — Set Up API Gateway

1. Go to **API Gateway → Create API → REST API**
2. Name it `MedicalImageAPI`
3. Create these 4 routes:

| Method | Path | Lambda Function |
|---|---|---|
| POST | `/images` | uploadImage |
| GET | `/patients/{patient_id}/images` | getPatientImages |
| POST | `/images/classify` | classifyImage |
| DELETE | `/images` | deleteImage |

4. Enable **CORS** on all routes
5. Deploy: **Actions → Deploy API → New Stage → `prod`**
6. Copy the **Invoke URL**

---

### Step 6 — Deploy SageMaker Model

1. Go to **SageMaker → Studio → JumpStart**
2. Search **Image Classification** and click Deploy
3. Settings:
   - Endpoint name: `medical-image-classifier`
   - Instance type: `ml.m5.xlarge`
   - IAM Role: **SageMakerRole**
4. Wait for **InService** status (~10 minutes)
5. Paste the endpoint name into `classifyImage.py`

> ⚠️ **Delete the endpoint after your demo** to avoid hourly charges. SageMaker → Inference → Endpoints → select → Delete.

---

### Step 7 — Set Up Cognito

1. Go to **Cognito → Create user pool**
2. Sign-in option: **Email**
3. User pool name: `MedicalImageUsers`
4. App client name: `MedicalImageWebApp` (uncheck "Generate client secret")
5. Copy the **Pool ID** and **Client ID** after creation

---

### Step 8 — Configure and Deploy Frontend

1. Open `front end/index.html` and update these 3 lines:

```javascript
const API_URL      = 'https://YOUR-API-ID.execute-api.us-east-2.amazonaws.com/prod';
const USER_POOL_ID = 'us-east-1_XXXXXXXXX';
const CLIENT_ID    = 'XXXXXXXXXXXXXXXXXXXXXXXXXX';
```

2. Upload `index.html` to your frontend S3 bucket
3. Open the Bucket website endpoint URL in your browser

---

## Testing Procedures

### Test 1: Create an Account
1. Click **Create Account** on the login screen
2. Enter your email and a password (min 8 characters)
3. Check your email for a 6-digit verification code and enter it
4. Click **Verify Email**

**Expected:** Account verified, redirected to Sign In ✅

---

### Test 2: Sign In
1. Enter your email and password and click **Sign In**

**Expected:** Dashboard loads with your email in the top right ✅

---

### Test 3: Upload a Medical Image
1. Click **Upload Image** tab
2. Enter Patient ID: `P001`, Scan Type: `X-Ray`, Body Part: `Chest`
3. Select a chest X-ray image and click **Upload to Cloud**

**Expected:** Success message with `image_id` returned ✅
**Verify in AWS:** S3 → images bucket → `images/` folder should contain the file

---

### Test 4: Search Patient Records
1. Click **Search Patient** tab
2. Enter `P001` and click **Search Records**

**Expected:** Image cards displayed with scan details and classification badge ✅
**Verify in AWS:** DynamoDB → MedicalImages → Explore items → record visible

---

### Test 5: AI Classification
1. Copy the `image_id` from the upload result
2. Click **AI Classify** tab
3. Enter Patient ID `P001`, paste the Image ID, and enter S3 Key as `images/<image_id>.jpg`
4. Click **Run AI Classification**

**Expected:** Normal or Abnormal result with confidence score ✅
**Verify in AWS:** DynamoDB record should now have `ml_classification` and `confidence_score` populated

---

### Test 6: Unauthorized Access
Send a request to the API without an Authorization header (use Postman or API Gateway test console):

```
POST https://YOUR-API-ID.execute-api.us-east-2.amazonaws.com/prod/images
(no Authorization header)
```

**Expected:** HTTP 401 Unauthorized ✅

---

### Test 7: Sign Out
1. Click **Sign Out** in the top right

**Expected:** Redirected to login screen, session cleared ✅

---

## Common Issues and Fixes

| Error | Likely Cause | Fix |
|---|---|---|
| `NoSuchKey` on classify | S3 key path mismatch | Check exact key in S3 console and match it in the test payload |
| `Endpoint not found` | SageMaker in different region | Add `region_name='us-east-1'` to the boto3 SageMaker client |
| `cannot import _imaging` | Wrong Pillow layer | Use the Klayers ARN from Step 4 |
| `400 Bad Request` from S3 | SSE-KMS encryption mismatch | Change bucket encryption to SSE-S3 |
| CORS error in browser | Missing headers | Enable CORS on API Gateway and add `Access-Control-Allow-Origin: *` to all Lambda responses |
| `Task timed out` | Lambda timeout too short | Increase timeout to 30 seconds in Lambda configuration |

---

## Dataset Used for Testing

**Kaggle Chest X-Ray Pneumonia Dataset**
- Link: https://www.kaggle.com/datasets/paultimothymooney/chest-xray-pneumonia
- Contains 5,863 labeled chest X-ray images (Normal and Pneumonia)
- Images from the `test/` folder were used for demo and validation

---

## References

- AWS Lambda Developer Guide: https://docs.aws.amazon.com/lambda/latest/dg/
- Amazon DynamoDB Developer Guide: https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/
- Amazon SageMaker JumpStart: https://docs.aws.amazon.com/sagemaker/latest/dg/studio-jumpstart.html
- Amazon Cognito Developer Guide: https://docs.aws.amazon.com/cognito/latest/developerguide/
- Kaggle Chest X-Ray Dataset: https://www.kaggle.com/datasets/paultimothymooney/chest-xray-pneumonia

---

*This project was built as part of Cloud Information Managemen Systems at UNB.*