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

def lambda_handler(event, context):
    try:
        body = json.loads(event['body'])
        
        if 'ticketId' not in body:
            return response(400, {'message': 'Thiếu ticketId!'})
        
        tickets_table = dynamodb.Table('Tickets')
        events_table  = dynamodb.Table('Events')
        
        # Tìm vé
        ticket = tickets_table.get_item(
            Key={'ticketId': body['ticketId']}
        ).get('Item')
        
        if not ticket:
            return response(404, {'message': 'Không tìm thấy vé!'})
        
        if ticket['status'] == 'cancelled':
            return response(400, {'message': 'Vé này đã bị hủy rồi!'})
        
        # Cập nhật trạng thái vé
        tickets_table.update_item(
            Key={'ticketId': body['ticketId']},
            UpdateExpression='SET #s = :status',
            ExpressionAttributeNames={'#s': 'status'},
            ExpressionAttributeValues={':status': 'cancelled'}
        )
        
        # Hoàn lại số vé cho sự kiện
        events_table.update_item(
            Key={'eventId': ticket['eventId']},
            UpdateExpression='SET remainingTickets = remainingTickets + :val',
            ExpressionAttributeValues={':val': Decimal(1)}
        )
        
        return response(200, {'message': 'Hủy vé thành công!'})
        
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
