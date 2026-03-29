import boto3
import json
from boto3.dynamodb.conditions import Key
from decimal import Decimal

dynamo = boto3.resource('dynamodb')
table = dynamo.Table('MedicalImages')

# Helper to convert Decimal to float for JSON
class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)

def lambda_handler(event, context):
    try:
        patient_id = event['pathParameters']['patient_id']
        response = table.query(
            KeyConditionExpression=Key('patient_id').eq(patient_id)
        )
        return {
            'statusCode': 200,
            'headers': {'Access-Control-Allow-Origin': '*'},
            'body': json.dumps(response['Items'], cls=DecimalEncoder)
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({'error': str(e)})
        }
