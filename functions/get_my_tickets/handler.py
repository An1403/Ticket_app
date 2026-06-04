import boto3
import json
from decimal import Decimal

# Kết nối LocalStack
dynamodb = boto3.resource(
    'dynamodb',
    endpoint_url='http://localstack:4566',
    region_name='us-east-1',
    aws_access_key_id='test',
    aws_secret_access_key='test'
)

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return int(obj)
        return super().default(obj)


def lambda_handler(event, context):
    try:
        body = json.loads(event['body']) if isinstance(event.get('body'), str) else event.get('body', {})

        user_id = body.get('userId')
        if not user_id:
            return response(400, {'message': 'Thiếu userId!'})

        tickets_table = dynamodb.Table('Tickets')
        events_table  = dynamodb.Table('Events')

        # Lấy tất cả vé của user
        result = tickets_table.scan(
            FilterExpression='userId = :uid',
            ExpressionAttributeValues={':uid': user_id}
        )
        tickets = result['Items']

        if not tickets:
            return response(200, {'tickets': []})

        # Lấy thêm thông tin sự kiện cho mỗi vé
        enriched = []
        for ticket in tickets:
            event_data = events_table.get_item(
                Key={'eventId': ticket['eventId']}
            ).get('Item', {})

            enriched.append({
                'ticketId':  ticket['ticketId'],
                'userId':    ticket['userId'],
                'eventId':   ticket['eventId'],
                'eventName': ticket.get('eventName', event_data.get('name', 'Không rõ')),
                'date':      event_data.get('date', ''),
                'location':  event_data.get('location', ''),
                'price':     int(event_data.get('price', 0)),
                'status':    ticket['status'],
                'createdAt': ticket.get('createdAt', '')
            })

        # Sắp xếp theo thời gian tạo mới nhất lên đầu
        enriched.sort(key=lambda x: x['createdAt'], reverse=True)

        return response(200, {'tickets': enriched})

    except Exception as e:
        return response(500, {'message': str(e)})


def response(status_code, body):
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
        },
        'body': json.dumps(body, cls=DecimalEncoder, ensure_ascii=False)
    }
