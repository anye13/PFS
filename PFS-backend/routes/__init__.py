# routes/__init__.py

def init_routes():
    """延迟导入路由，防止循环导入"""
    from . import auth, users, posts, comments, pets, ai, messages, uploads, admin, search
    return [auth, users, posts, comments, pets, ai, messages, uploads, admin, search]

__all__ = ["init_routes"]