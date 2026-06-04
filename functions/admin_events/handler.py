import boto3
import json
import uuid
from decimal import Decimal

dynamodb = boto3.resource(
    'dynamodb',
    endpoint_url='http://localstack:4566',
    region_name='us-east-1',
    aws_access_key_id='test',
    aws_secret_access_key='test'
)

ADMIN_EMAIL = 'admin@ticketapp.com'

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return int(obj)
        return super().default(obj)

def lambda_handler(event, context):
    try:
        body = json.loads(event['body']) if isinstance(event.get('body'), str) else event.get('body', {})
        action = body.get('action')

        # Kiểm tra quyền admin
        if body.get('email') != ADMIN_EMAIL:
            return response(403, {'message': 'Không có quyền truy cập!'})

        if action == 'add':
            return add_event(body)
        elif action == 'update':
            return update_event(body)
        elif action == 'delete':
            return delete_event(body)
        elif action == 'list':
            return list_events()
        elif action == 'list_tickets':
            return list_all_tickets()
        else:
            return response(400, {'message': 'Action không hợp lệ!'})

    except Exception as e:
        return response(500, {'message': str(e)})


def add_event(body):
    required = ['name','date','location','totalTickets','price']
    if not all(k in body for k in required):
        return response(400, {'message': 'Thiếu thông tin sự kiện!'})

    table    = dynamodb.Table('Events')
    event_id = 'evt-' + str(uuid.uuid4())[:8]
    tickets  = int(body['totalTickets'])

    table.put_item(Item={
        'eventId':          event_id,
        'name':             body['name'],
        'date':             body['date'],
        'location':         body['location'],
        'totalTickets':     Decimal(tickets),
        'remainingTickets': Decimal(tickets),
        'price':            Decimal(int(body['price'])),
        'description':      body.get('description', ''),
    })
    return response(200, {'message': 'Thêm sự kiện thành công!', 'eventId': event_id})


def update_event(body):
    if 'eventId' not in body:
        return response(400, {'message': 'Thiếu eventId!'})

    table = dynamodb.Table('Events')
    table.update_item(
        Key={'eventId': body['eventId']},
        UpdateExpression='SET #n=:n, #d=:d, loc=:loc, price=:p, description=:desc',
        ExpressionAttributeNames={'#n':'name','#d':'date'},
        ExpressionAttributeValues={
            ':n':   body.get('name',''),
            ':d':   body.get('date',''),
            ':loc': body.get('location',''),
            ':p':   Decimal(int(body.get('price',0))),
            ':desc':body.get('description',''),
        }
    )
    return response(200, {'message': 'Cập nhật thành công!'})


def delete_event(body):
    if 'eventId' not in body:
        return response(400, {'message': 'Thiếu eventId!'})

    dynamodb.Table('Events').delete_item(Key={'eventId': body['eventId']})
    return response(200, {'message': 'Xóa sự kiện thành công!'})


def list_events():
    result = dynamodb.Table('Events').scan()
    return response(200, {'events': result['Items']})


def list_all_tickets():
    tickets_table = dynamodb.Table('Tickets')
    users_table   = dynamodb.Table('Users')

    tickets = tickets_table.scan()['Items']
    users   = {u['userId']: u for u in users_table.scan()['Items']}

    enriched = []
    for t in tickets:
        user = users.get(t['userId'], {})
        enriched.append({
            'ticketId':  t['ticketId'],
            'eventName': t.get('eventName',''),
            'eventId':   t['eventId'],
            'userId':    t['userId'],
            'userName':  user.get('name','Không rõ'),
            'userEmail': user.get('email',''),
            'status':    t['status'],
            'createdAt': t.get('createdAt',''),
        })

    enriched.sort(key=lambda x: x['createdAt'], reverse=True)
    return response(200, {'tickets': enriched})


def response(status_code, body):
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
        },
        'body': json.dumps(body, cls=DecimalEncoder, ensure_ascii=False)
    }