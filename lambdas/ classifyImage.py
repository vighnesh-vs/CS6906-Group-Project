import boto3
import json
import io
from PIL import Image
import numpy as np
from decimal import Decimal

s3 = boto3.client('s3')
sagemaker_runtime = boto3.client('sagemaker-runtime', region_name='us-east-2')
dynamo = boto3.resource('dynamodb')
table = dynamo.Table('MedicalImages')

BUCKET = 'medical-image-cloud-project'
ENDPOINT = 'medical-image-classifier2'

def preprocess_image(image_bytes):
    """Resize and normalize image for the model"""
    img = Image.open(io.BytesIO(image_bytes)).convert('RGB')
    img = img.resize((224, 224))  # ResNet expects 224x224
    img_array = np.array(img).astype('float32')
    # Normalize to [0,1]
    img_array = img_array / 255.0
    # Convert to bytes for SageMaker
    buffer = io.BytesIO()
    Image.fromarray((img_array * 255).astype(np.uint8)).save(buffer, format='JPEG')
    return buffer.getvalue()

def lambda_handler(event, context):
    try:
        body = json.loads(event['body'])
        patient_id = body['patient_id']
        image_id = body['image_id']
        s3_key = body.get('s3_key', f'images/{image_id}.jpg')

        # Step 1: Get image from S3
        print(f'Fetching image from S3: {s3_key}')
        s3_response = s3.get_object(Bucket=BUCKET, Key=s3_key)
        image_bytes = s3_response['Body'].read()

        # Step 2: Preprocess image
        processed_image = preprocess_image(image_bytes)

        # Step 3: Call SageMaker endpoint
        print(f'Calling SageMaker endpoint: {ENDPOINT}')
        sm_response = sagemaker_runtime.invoke_endpoint(
            EndpointName=ENDPOINT,
            ContentType='application/x-image',
            Body=processed_image
        )

        # Step 4: Parse result
        result = json.loads(sm_response['Body'].read().decode('utf-8'))
        print(f'SageMaker result: {result}')

        # Result is a list of probabilities [prob_class0, prob_class1, ...]
        # For chest X-ray: class 0 = Normal, class 1 = Pneumonia/Abnormal
        if isinstance(result, list):
            probabilities = result
        else:
            probabilities = result.get('probabilities', result.get('scores', [0.5, 0.5]))

        # Get the predicted class and confidence
        predicted_class = int(np.argmax(probabilities))
        confidence = float(max(probabilities))
        classification = 'Normal' if predicted_class == 0 else 'Abnormal'
        tags = ['clear-lungs'] if classification == 'Normal' else ['pneumonia', 'abnormality-detected']

        # Step 5: Update DynamoDB with real result
        table.update_item(
            Key={'patient_id': patient_id, 'image_id': image_id},
            UpdateExpression='SET ml_classification = :c, confidence_score = :s, tags = :t',
            ExpressionAttributeValues={
                ':c': classification,
                ':s': Decimal(str(round(confidence, 4))),
                ':t': tags
            }
        )

        print(f'Classification complete: {classification} ({confidence:.2%} confidence)')

        return {
            'statusCode': 200,
            'headers': {'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({
                'classification': classification,
                'confidence': round(confidence, 4),
                'confidence_percent': f'{confidence:.1%}',
                'tags': tags,
                'model': 'SageMaker JumpStart - ResNet50'
            })
        }

    except Exception as e:
        print(f'Error: {str(e)}')
        return {
            'statusCode': 500,
            'headers': {'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({'error': str(e)})
        }
