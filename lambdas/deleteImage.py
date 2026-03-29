import boto3
import json

s3 = boto3.client('s3')
dynamo = boto3.resource('dynamodb')
table = dynamo.Table('MedicalImages')
BUCKET = 'medical-image-cloud-project'

def lambda_handler(event, context):
    try:
        body = json.loads(event['body'])
        patient_id = body['patient_id']
        image_id = body['image_id']
        s3_key = body.get('s3_key', f'images/{image_id}.jpg')

        # Delete from S3
        s3.delete_object(Bucket=BUCKET, Key=s3_key)

        # Delete from DynamoDB
        table.delete_item(
            Key={'patient_id': patient_id, 'image_id': image_id}
        )
        return {
            'statusCode': 200,
            'headers': {'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({'message': 'Image deleted successfully'})
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({'error': str(e)})
        }
