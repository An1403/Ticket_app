#!/bin/bash

export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=us-east-1
ENDPOINT=http://localhost:4566
REGION=us-east-1

echo "===== Bắt đầu setup ====="

# ── 1. TẠO BẢNG DYNAMODB ──
echo "1. Tạo bảng DynamoDB..."

aws --endpoint-url=$ENDPOINT dynamodb create-table \
    --table-name Users \
    --attribute-definitions AttributeName=userId,AttributeType=S \
    --key-schema AttributeName=userId,KeyType=HASH \
    --billing-mode PAY_PER_REQUEST \
    --region $REGION 2>/dev/null || echo "   Users đã tồn tại, bỏ qua."

aws --endpoint-url=$ENDPOINT dynamodb create-table \
    --table-name Events \
    --attribute-definitions AttributeName=eventId,AttributeType=S \
    --key-schema AttributeName=eventId,KeyType=HASH \
    --billing-mode PAY_PER_REQUEST \
    --region $REGION 2>/dev/null || echo "   Events đã tồn tại, bỏ qua."

aws --endpoint-url=$ENDPOINT dynamodb create-table \
    --table-name Tickets \
    --attribute-definitions AttributeName=ticketId,AttributeType=S \
    --key-schema AttributeName=ticketId,KeyType=HASH \
    --billing-mode PAY_PER_REQUEST \
    --region $REGION 2>/dev/null || echo "   Tickets đã tồn tại, bỏ qua."

# ── 2. THÊM DỮ LIỆU MẪU ──
echo "2. Thêm dữ liệu sự kiện mẫu..."

aws --endpoint-url=$ENDPOINT dynamodb put-item \
    --table-name Events \
    --region $REGION \
    --item '{
        "eventId":          {"S": "evt-001"},
        "name":             {"S": "Concert Sơn Tùng MTP"},
        "date":             {"S": "2025-12-31"},
        "location":         {"S": "Hà Nội"},
        "totalTickets":     {"N": "100"},
        "remainingTickets": {"N": "100"},
        "price":            {"N": "500000"},
        "description":      {"S": "Đêm nhạc hoành tráng"}
    }' 2>/dev/null

aws --endpoint-url=$ENDPOINT dynamodb put-item \
    --table-name Events \
    --region $REGION \
    --item '{
        "eventId":          {"S": "evt-002"},
        "name":             {"S": "Lễ hội âm nhạc Hoa Sen"},
        "date":             {"S": "2026-01-15"},
        "location":         {"S": "TP.HCM"},
        "totalTickets":     {"N": "200"},
        "remainingTickets": {"N": "200"},
        "price":            {"N": "300000"},
        "description":      {"S": "Lễ hội âm nhạc mùa xuân"}
    }' 2>/dev/null

aws --endpoint-url=$ENDPOINT dynamodb put-item \
    --table-name Events \
    --region $REGION \
    --item '{
        "eventId":          {"S": "evt-003"},
        "name":             {"S": "Vietnam Music Festival"},
        "date":             {"S": "2026-02-20"},
        "location":         {"S": "Đà Nẵng"},
        "totalTickets":     {"N": "150"},
        "remainingTickets": {"N": "150"},
        "price":            {"N": "400000"},
        "description":      {"S": "Festival âm nhạc quốc tế"}
    }' 2>/dev/null

# ── 3. TẠO S3 BUCKET ──
echo "3. Tạo S3 bucket..."
aws --endpoint-url=$ENDPOINT s3 mb s3://ticket-app-frontend \
    --region $REGION 2>/dev/null || echo "   Bucket đã tồn tại, bỏ qua."

# ── 4. DEPLOY TẤT CẢ LAMBDA FUNCTIONS ──
echo "4. Deploy Lambda Functions..."

FUNCTIONS="register login get_events book_ticket cancel_ticket get_my_tickets admin_events admin_stats"

for func in $FUNCTIONS; do
    FUNC_DIR="/etc/localstack/init/functions_src/$func"

    if [ ! -d "$FUNC_DIR" ]; then
        echo "   [SKIP] $func - không tìm thấy thư mục"
        continue
    fi

    echo "   Deploying $func..."

    # Zip function
    cd "$FUNC_DIR"
    zip -r /tmp/${func}.zip handler.py > /dev/null 2>&1

    # Xóa function cũ nếu có
    aws --endpoint-url=$ENDPOINT lambda delete-function \
        --function-name $func \
        --region $REGION > /dev/null 2>&1

    # Deploy function mới
    aws --endpoint-url=$ENDPOINT lambda create-function \
        --function-name $func \
        --runtime python3.11 \
        --handler handler.lambda_handler \
        --role arn:aws:iam::000000000000:role/lambda-role \
        --zip-file fileb:///tmp/${func}.zip \
        --region $REGION > /dev/null 2>&1

    if [ $? -eq 0 ]; then
        echo "   ✓ $func xong!"
    else
        echo "   ✗ $func thất bại!"
    fi

    cd /
done

echo "===== Setup hoàn tất ====="