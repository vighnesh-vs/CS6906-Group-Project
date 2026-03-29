import boto3
import json
import base64
import uuid
from datetime import datetime

s3 = boto3.client('s3')
dynamo = boto3.resource('dynamodb')
table = dynamo.Table('MedicalImages')
BUCKET = 'medical-image-cloud-project'

def lambda_handler(event, context):
    try:
        body = json.loads(event['body'])
        image_data = base64.b64decode(body['image'])
        patient_id = body['patient_id']
        scan_type = body.get('scan_type', 'Unknown')
        body_part = body.get('body_part', 'Unknown')
        image_id = str(uuid.uuid4())
        s3_key = f'images/{image_id}.jpg'

        # Upload image to S3
        s3.put_object(
            Bucket=BUCKET,
            Key=s3_key,
            Body=image_data,
            ContentType='image/jpeg'
        )

        # Save metadata to DynamoDB
        table.put_item(Item={
            'patient_id': patient_id,
            'image_id': image_id,
            'scan_type': scan_type,
            'body_part': body_part,
            'upload_date': datetime.now().isoformat(),
            's3_key': s3_key,
            'ml_classification': 'Pending',
            'confidence_score': 0
        })

        return {
            'statusCode': 200,
            'headers': {'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({
                'message': 'Image uploaded successfully',
                'image_id': image_id
            })
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({'error': str(e)})
        }
