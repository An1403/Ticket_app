import boto3
import json
import uuid
from datetime import datetime
from decimal import Decimal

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
        
        if not all(k in body for k in ['userId', 'eventId']):
            return response(400, {'message': 'Thiếu thông tin!'})
        
        events_table  = dynamodb.Table('Events')
        tickets_table = dynamodb.Table('Tickets')
        
        # Lấy thông tin sự kiện
        event_data = events_table.get_item(
            Key={'eventId': body['eventId']}
        ).get('Item')
        
        if not event_data:
            return response(404, {'message': 'Sự kiện không tồn tại!'})
        
        if int(event_data['remainingTickets']) <= 0:
            return response(400, {'message': 'Sự kiện đã hết vé!'})
        
        # Trừ số vé còn lại
        events_table.update_item(
            Key={'eventId': body['eventId']},
            UpdateExpression='SET remainingTickets = remainingTickets - :val',
            ExpressionAttributeValues={':val': Decimal(1)}
        )
        
        # Tạo vé mới
        ticket_id = str(uuid.uuid4())
        tickets_table.put_item(Item={
            'ticketId':  ticket_id,
            'userId':    body['userId'],
            'eventId':   body['eventId'],
            'eventName': event_data['name'],
            'status':    'booked',
            'createdAt': str(datetime.now())
        })
        
        return response(200, {
            'message':   'Đặt vé thành công!',
            'ticketId':  ticket_id,
            'eventName': event_data['name'],
            'date':      event_data['date'],
            'location':  event_data['location']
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
