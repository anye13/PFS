"""
测试密码重置功能
使用方法：python test_password_reset.py
"""

import requests
import json

BASE_URL = "http://localhost:8000/api/v1"

def test_request_password_reset():
    """测试请求重置密码（发送验证码）"""
    print("\n=== 测试 1: 请求重置密码 ===")
    
    # 使用一个已注册的邮箱测试
    email = "test@example.com"
    
    response = requests.post(
        f"{BASE_URL}/auth/request-password-reset",
        json={"email": email}
    )
    
    print(f"状态码：{response.status_code}")
    print(f"响应：{json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    return response.status_code == 200


def test_reset_password():
    """测试重置密码"""
    print("\n=== 测试 2: 重置密码 ===")
    
    # 需要从控制台输入验证码
    email = input("请输入邮箱：")
    code = input("请输入验证码：")
    new_password = input("请输入新密码：")
    
    response = requests.post(
        f"{BASE_URL}/auth/reset-password",
        json={
            "email": email,
            "code": code,
            "new_password": new_password
        }
    )
    
    print(f"状态码：{response.status_code}")
    print(f"响应：{json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    return response.status_code == 200


def main():
    print("🔐 密码重置功能测试")
    print("=" * 50)
    
    # 测试发送验证码
    if test_request_password_reset():
        print("\n✅ 发送验证码成功！")
        print("\n请查看控制台输出的验证码（实际项目中应该是邮件）")
        
        # 询问是否继续测试重置密码
        choice = input("\n是否继续测试重置密码？(y/n): ")
        if choice.lower() == 'y':
            if test_reset_password():
                print("\n✅ 密码重置成功！")
            else:
                print("\n❌ 密码重置失败！")
    else:
        print("\n❌ 发送验证码失败！")


if __name__ == "__main__":
    main()
