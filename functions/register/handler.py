import boto3
import json
import hashlib
import uuid

# Kết nối LocalStack
dynamodb = boto3.resource(
    'dynamodb',
    endpoint_url='http://localstack:4566',
    region_name='us-east-1',
    aws_access_key_id='test',
    aws_secret_access_key='test'
)

def lambda_handler(event, context):
    try:
        body = json.loads(event['body'])
        
        # Kiểm tra đủ thông tin chưa
        if not all(k in body for k in ['email', 'password', 'name']):
            return response(400, {'message': 'Thiếu thông tin!'})
        
        table = dynamodb.Table('Users')
        
        # Kiểm tra email đã tồn tại chưa
        existing = table.scan(
            FilterExpression='email = :email',
            ExpressionAttributeValues={':email': body['email']}
        )
        if existing['Items']:
            return response(400, {'message': 'Email đã được đăng ký!'})
        
        # Hash password
        password = hashlib.sha256(
            body['password'].encode()
        ).hexdigest()
        
        # Lưu user mới
        user_id = str(uuid.uuid4())
        table.put_item(Item={
            'userId':   user_id,
            'email':    body['email'],
            'password': password,
            'name':     body['name']
        })
        
        return response(200, {
            'message': 'Đăng ký thành công!',
            'userId': user_id
        })
        
    except Exception as e:
        return response(500, {'message': str(e)})


def response(status_code, body):
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
        },
        'body': json.dumps(body, ensure_ascii=False)
    }
