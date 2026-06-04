import boto3
import json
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

        if body.get('email') != ADMIN_EMAIL:
            return response(403, {'message': 'Không có quyền!'})

        events  = dynamodb.Table('Events').scan()['Items']
        tickets = dynamodb.Table('Tickets').scan()['Items']
        users   = dynamodb.Table('Users').scan()['Items']

        booked    = [t for t in tickets if t['status'] == 'booked']
        cancelled = [t for t in tickets if t['status'] == 'cancelled']

        # Doanh thu theo sự kiện
        event_map = {e['eventId']: e for e in events}
        revenue_by_event = {}
        for t in booked:
            eid  = t['eventId']
            e    = event_map.get(eid, {})
            price = int(e.get('price', 0))
            revenue_by_event[eid] = revenue_by_event.get(eid, {
                'name': e.get('name',''),
                'revenue': 0,
                'tickets': 0
            })
            revenue_by_event[eid]['revenue'] += price
            revenue_by_event[eid]['tickets'] += 1

        total_revenue = sum(v['revenue'] for v in revenue_by_event.values())

        return response(200, {
            'totalEvents':    len(events),
            'totalUsers':     len(users),
            'totalTickets':   len(tickets),
            'bookedTickets':  len(booked),
            'cancelledTickets': len(cancelled),
            'totalRevenue':   total_revenue,
            'revenueByEvent': list(revenue_by_event.values()),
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
        'body': json.dumps(body, cls=DecimalEncoder, ensure_ascii=False)
    }