"""
测试搜索功能
"""
import requests

BASE_URL = "http://localhost:8000"

def test_search():
    # 1. 登录 admin 账号
    print("=== 登录 admin 账号 ===")
    login_response = requests.post(f"{BASE_URL}/api/v1/auth/login", data={
        "username": "admin",
        "password": "123456",
        "grant_type": "password",
        "scope": ""
    })
    
    if login_response.status_code != 200:
        print(f"❌ 登录失败：{login_response.status_code}")
        return
    
    token = login_response.json().get("data", {}).get("access_token")
    user_id = login_response.json().get("data", {}).get("user", {}).get("user_id")
    print(f"✅ 登录成功！用户 ID: {user_id}\n")
    
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    # 2. 测试全局搜索
    print("=== 测试全局搜索：猫咪 ===")
    search_query = "猫咪"
    response = requests.get(
        f"{BASE_URL}/api/v1/search",
        params={"query": search_query, "page": 1, "size": 10},
        headers=headers
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ 全局搜索成功!")
        data = result.get('data', {})
        
        posts_count = len(data.get('posts', {}).get('data', []))
        users_count = len(data.get('users', {}).get('data', []))
        hashtags_count = len(data.get('hashtags', {}).get('data', []))
        
        print(f"   - 帖子：{posts_count} 条")
        print(f"   - 用户：{users_count} 个")
        print(f"   - 话题：{hashtags_count} 个")
        
        if data.get('posts', {}).get('data'):
            print(f"\n   找到的帖子:")
            for post in data['posts']['data'][:3]:
                print(f"      - {post.get('title')}")
    else:
        print(f"❌ 搜索失败：{response.status_code}")
        print(f"响应内容：{response.text}")
    
    print()
    
    # 3. 测试搜索帖子
    print("=== 测试搜索帖子：护理 ===")
    response = requests.get(
        f"{BASE_URL}/api/v1/search/posts",
        params={"query": "护理", "page": 1, "size": 10},
        headers=headers
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ 搜索帖子成功!")
        data = result.get('data', {})
        posts_count = len(data.get('posts', []))
        total = data.get('pagination', {}).get('total', 0)
        print(f"   - 找到 {posts_count}/{total} 篇帖子")
        
        if data.get('posts'):
            print(f"\n   前 3 篇帖子:")
            for post in data['posts'][:3]:
                print(f"      - {post.get('title')}")
    else:
        print(f"❌ 搜索失败：{response.status_code}")
    
    print()
    
    # 4. 测试获取搜索历史
    print("=== 测试获取搜索历史 ===")
    response = requests.get(
        f"{BASE_URL}/api/v1/search/history",
        headers=headers
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ 获取搜索历史成功!")
        histories = result.get('data', {}).get('histories', [])
        print(f"   - 共有 {len(histories)} 条搜索记录")
        
        if histories:
            print(f"\n   最近 5 条记录:")
            for h in histories[:5]:
                print(f"      - {h.get('query')} ({h.get('search_type')})")
    else:
        print(f"❌ 获取失败：{response.status_code}")
    
    print("\n=== 测试完成 ===")

if __name__ == "__main__":
    test_search()
