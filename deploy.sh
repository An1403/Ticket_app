#!/bin/bash

export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_DEFAULT_REGION=ap-southeast-1
ENDPOINT=http://localhost:4566
REGION=ap-southeast-1

echo "===== Bắt đầu deploy Lambda Functions ====="

for func in register login get_events book_ticket cancel_ticket get_my_tickets; do
    echo "Đang deploy: $func..."
    
    # Xóa function cũ nếu có
    aws --endpoint-url=$ENDPOINT lambda delete-function \
        --function-name $func \
        --region $REGION 2>/dev/null
    
    # Đóng gói
    cd functions/$func
    zip -r function.zip handler.py
    
    # Deploy
    aws --endpoint-url=$ENDPOINT lambda create-function \
        --function-name $func \
        --runtime python3.11 \
        --handler handler.lambda_handler \
        --role arn:aws:iam::000000000000:role/lambda-role \
        --zip-file fileb://function.zip \
        --region $REGION
    
    rm function.zip
    cd ../..
    
    echo "$func deploy xong!"
done

echo "===== Deploy hoàn tất ====="