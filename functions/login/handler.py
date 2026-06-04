import boto3
import json
import hashlib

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
        
        if not all(k in body for k in ['email', 'password']):
            return response(400, {'message': 'Thiếu email hoặc mật khẩu!'})
        
        table = dynamodb.Table('Users')
        result = table.scan(
            FilterExpression='email = :email',
            ExpressionAttributeValues={':email': body['email']}
        )
        
        if not result['Items']:
            return response(401, {'message': 'Email không tồn tại!'})
        
        user = result['Items'][0]
        password = hashlib.sha256(body['password'].encode()).hexdigest()
        
        if user['password'] != password:
            return response(401, {'message': 'Sai mật khẩu!'})
        
        return response(200, {
            'message': 'Đăng nhập thành công!',
            'userId': user['userId'],
            'name':   user['name'],
            'email':  user['email']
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
