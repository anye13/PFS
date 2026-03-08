from datetime import datetime
from typing import Any, Optional
from schemas.common import ResponseModel  # 修改为绝对导入


def success_response(data: Optional[Any] = None, message: str = "操作成功"):
    """
    成功响应
    """
    return {
        "status": "success",
        "message": message,
        "data": data,
        "timestamp": datetime.now().isoformat()
    }


def error_response(message: str = "操作失败", error_code: str = "ERROR", details: Optional[Any] = None):
    """
    错误响应
    """
    response = {
        "status": "error",
        "message": message,
        "error_code": error_code,
        "timestamp": datetime.now().isoformat()
    }
    
    if details:
        response["details"] = details
    
    return response