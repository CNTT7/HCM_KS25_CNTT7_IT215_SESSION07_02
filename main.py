# STT Dữ liệu/Endpoint gửi lên  Kết quả hiện tại (Mã HTTP + Body)  Kết quả đúng mong muốn  Lỗi phát hiện
# 1	PUT /orders/999/status Body: {"status": "SHIPPING"} HTTP 200 OK { "statusCode": 200, "message": "Cập nhật thành công", "data": null HTTP 404 Not Found {"detail": "Order not found"} Lỗi lọt luồng (Control Flow Leak): Không chặn đứng hàm khi kiểm tra thấy đơn hàng không tồn tại. Hệ thống vẫn chạy đến cuối và trả về mã thành công 200 kèm dữ liệu rỗng (null).
# 2 PUT /orders/1/status Body: {"status": "TRONG_SANG"} HTTP 200 OK  "error": "Trạng thái không hợp lệ" HTTP 422 Unprocessable Entity (hoặc 400 Bad Request) "detail": "..." Lỗi mã trạng thái "ảo" và Validation: Trả về HTTP 200 cho một request sai dữ liệu đầu vào. Việc viết cứng luật kiểm tra trạng thái trong hàm thay vì tận dụng Pydantic Literal hoặc Enum làm lọt các trạng thái lạ (như "ERROR_CANCEL") phá vỡ dữ liệu hệ thống.


from enum import Enum
from typing import Literal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

# Định nghĩa tập trạng thái tập trung (Xóa bỏ Magic Number/String)
class OrderStatus(str, Enum):
    PENDING = "PENDING"
    SHIPPING = "SHIPPING"
    DELIVERED = "DELIVERED"

# Schema đầu vào áp dụng luôn Enum để FastAPI tự động validate từ vòng gửi xe (Trả về 422 nếu sai)
class StatusUpdate(BaseModel):
    status: OrderStatus 

orders_db = [
    {"id": 1, "customer_name": "Nguyen Van A", "status": "PENDING"},
    {"id": 2, "customer_name": "Tran Thi B", "status": "SHIPPING"}
]

@app.put("/orders/{order_id}/status")
def update_order_status(order_id: int, data: StatusUpdate):
    # Tìm kiếm đơn hàng
    order = next((o for o in orders_db if o["id"] == order_id), None)
    
    # Tư duy: Sai là RAISE ngay lập tức để ngắt luồng xử lý độc hại
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    # Nếu vượt qua vòng check phía trên, tức là dữ liệu đã ĐÚNG -> Tiến hành cập nhật và RETURN
    order["status"] = data.status.value
    return {"message": "Cập nhật thành công", "data": order}