from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any
import openai
import os
import json
import re
from datetime import datetime
from zhipuai import ZhipuAI

# 分别导入所需的模块
import schemas
import models
import database
import crud
from core.security import get_current_user
from utils.response import success_response, error_response

router = APIRouter(prefix="/ai", tags=["AI助手模块"])

# 从环境变量获取API密钥
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ZHIPUAI_API_KEY = os.getenv("ZHIPUAI_API_KEY", "")


class RuleBasedAI:
    """基于规则的AI助手"""
    def __init__(self, knowledge_base_path: str = "data/pet_knowledge.json"):
        self.knowledge_base = self._load_knowledge_base(knowledge_base_path)
        self.rules = self._build_rules()
    
    def _load_knowledge_base(self, path: str) -> Dict:
        """加载本地知识库"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return {
                "categories": {
                    "health": [],
                    "behavior": [],
                    "diet": [],
                    "training": []
                }
            }
    
    def _build_rules(self) -> list:
        """构建规则库"""
        rules = []
        
        # 健康相关规则
        health_keywords = ["拉肚子", "呕吐", "发烧", "咳嗽", "打喷嚏", "皮肤病", "精神不好", "没食欲"]
        for keyword in health_keywords:
            rules.append({
                "pattern": re.compile(keyword),
                "category": "health",
                "response": f"关于{keyword}的问题，建议观察宠物精神状态和食欲。如果情况持续超过24小时，请及时就医。"
            })
        
        # 行为相关规则
        behavior_keywords = ["咬人", "乱叫", "拆家", "随地大小便", "挑食"]
        for keyword in behavior_keywords:
            rules.append({
                "pattern": re.compile(keyword),
                "category": "behavior",
                "response": f"对于{keyword}的行为问题，建议通过耐心训练和正向激励来改善。保持一致性很重要。"
            })
        
        # 饮食相关规则
        diet_keywords = ["吃什么", "不能吃", "食物", "喂食", "营养", "零食"]
        for keyword in diet_keywords:
            rules.append({
                "pattern": re.compile(keyword),
                "category": "diet",
                "response": "宠物饮食需要注意营养均衡，避免喂食巧克力、葡萄、洋葱等有害食物。建议选择适合宠物年龄和体型的专业食品。"
            })
        
        # 训练相关规则
        training_keywords = ["训练", "教", "学习", "服从", "指令"]
        for keyword in training_keywords:
            rules.append({
                "pattern": re.compile(keyword),
                "category": "training",
                "response": f"对于{keyword}，建议采用正向激励的方法，保持耐心和一致性，逐步建立良好的行为习惯。"
            })
        
        return rules
    
    def get_response(self, query: str, context: list = None) -> Dict:
        """获取AI回复"""
        # 首先检查预设问题
        for category, questions in self.knowledge_base["categories"].items():
            for qa in questions:
                if qa["question"] in query:
                    return {
                        "response": qa["answer"],
                        "category": category,
                        "confidence": 0.9
                    }
        
        # 规则匹配
        matched_rules = []
        for rule in self.rules:
            if rule["pattern"].search(query):
                matched_rules.append(rule)
        
        if matched_rules:
            # 返回匹配度最高的规则
            best_rule = matched_rules[0]
            return {
                "response": best_rule["response"],
                "category": best_rule["category"],
                "confidence": 0.7
            }
        
        # 默认回复
        return {
            "response": "这个问题我需要更多信息才能准确回答。您可以详细描述一下情况吗？也可以尝试询问关于宠物健康、行为、饮食或训练方面的问题。",
            "category": "general",
            "confidence": 0.3
        }


# 初始化规则AI
rule_ai = RuleBasedAI()


@router.post("/chat", response_model=schemas.ResponseModel)
async def ai_chat(
    chat_request: schemas.ChatRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    AI聊天功能 - 结合规则引擎和外部AI服务
    """
    try:
        # 优先使用规则引擎
        rule_response = rule_ai.get_response(chat_request.message)
        
        if rule_response["confidence"] > 0.8:
            # 规则引擎有高置信度回答，直接返回
            response = rule_response["response"]
            source = "rule_engine"
        elif ZHIPUAI_API_KEY and ZHIPUAI_API_KEY != "":
            # 使用智谱AI服务
            try:
                client = ZhipuAI(api_key=ZHIPUAI_API_KEY)
                
                # 准备对话历史
                messages = [
                    {"role": "system", "content": "你是一个专业的宠物顾问，专门回答关于宠物护理、健康、行为、饮食等相关问题。请用友好、专业、准确的方式回答用户的问题。"},
                    {"role": "user", "content": chat_request.message}
                ]
                
                # 调用智谱AI API
                response_obj = client.chat.completions.create(
                    model="glm-4",  # 智谱AI的最新模型
                    messages=messages,
                    max_tokens=500,
                    temperature=0.7
                )
                
                response = response_obj.choices[0].message.content
                source = "zhipuai"
            except Exception as zhipu_error:
                # 智谱AI调用失败，回退到OpenAI
                if OPENAI_API_KEY and OPENAI_API_KEY != "":
                    client = openai.OpenAI(api_key=OPENAI_API_KEY)
                    
                    messages = [
                        {"role": "system", "content": "你是一个专业的宠物顾问，专门回答关于宠物护理、健康、行为、饮食等相关问题。请用友好、专业、准确的方式回答用户的问题。"},
                        {"role": "user", "content": chat_request.message}
                    ]
                    
                    response_obj = client.chat.completions.create(
                        model="gpt-3.5-turbo",
                        messages=messages,
                        max_tokens=500,
                        temperature=0.7
                    )
                    
                    response = response_obj.choices[0].message.content
                    source = "openai"
                else:
                    # 都不可用时使用规则引擎
                    response = rule_response["response"]
                    source = "rule_engine"
        elif OPENAI_API_KEY and OPENAI_API_KEY != "":
            # 使用OpenAI服务
            client = openai.OpenAI(api_key=OPENAI_API_KEY)
            
            # 准备对话历史
            messages = [
                {"role": "system", "content": "你是一个专业的宠物顾问，专门回答关于宠物护理、健康、行为、饮食等相关问题。请用友好、专业、准确的方式回答用户的问题。"},
                {"role": "user", "content": chat_request.message}
            ]
            
            # 调用OpenAI API
            response_obj = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages,
                max_tokens=500,
                temperature=0.7
            )
            
            response = response_obj.choices[0].message.content
            source = "openai"
        else:
            # 使用规则引擎的默认回答
            response = rule_response["response"]
            source = "rule_engine"
        
        # 保存对话记录到数据库
        conversation_id = chat_request.conversation_id or f"conv_{current_user.id}_{datetime.now().timestamp()}"
        
        # 创建或获取对话记录
        existing_conv = db.query(models.AIConversation).filter_by(
            conversation_id=conversation_id
        ).first()
        
        if not existing_conv:
            ai_conversation = models.AIConversation(
                conversation_id=conversation_id,
                user_id=current_user.id,
                title=chat_request.message[:50] if len(chat_request.message) > 50 else chat_request.message
            )
            db.add(ai_conversation)
            db.commit()
            db.refresh(ai_conversation)
        else:
            ai_conversation = existing_conv
            
        # 创建消息记录
        ai_message = models.AIMessage(
            conversation_id=ai_conversation.id,
            sender="user",
            content=chat_request.message
        )
        db.add(ai_message)
        
        ai_response = models.AIMessage(
            conversation_id=ai_conversation.id,
            sender="ai",
            content=response
        )
        db.add(ai_response)
        
        # 更新对话时间
        ai_conversation.updated_at = datetime.utcnow()
        db.commit()
        
        return success_response(
            data={
                "response": response,
                "conversation_id": conversation_id,
                "source": source,
                "confidence": rule_response.get("confidence", 0.0)
            },
            message="AI回复成功"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI服务错误: {str(e)}")


@router.post("/generate-content", response_model=schemas.ResponseModel)
async def generate_content(
    content_request: schemas.ContentGenerationRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    AI内容生成功能
    """
    try:
        if ZHIPUAI_API_KEY and ZHIPUAI_API_KEY != "":
            # 使用智谱AI服务
            try:
                client = ZhipuAI(api_key=ZHIPUAI_API_KEY)
                
                # 根据请求类型生成不同类型的内容
                if content_request.content_type == "title":
                    prompt = f"为以下宠物相关内容生成一个吸引人的中文标题：{content_request.prompt}。只需要返回标题，不要其他内容。"
                elif content_request.content_type == "content":
                    prompt = f"基于以下主题生成一篇宠物相关的文章内容：{content_request.prompt}。文章长度约{content_request.length or 300}字，要求内容专业且易懂。"
                elif content_request.content_type == "hashtags":
                    prompt = f"为以下宠物相关内容生成5-10个相关的中文标签（hashtags），使用#号开头：{content_request.prompt}。每个标签后面加空格分隔。"
                elif content_request.content_type == "summary":
                    prompt = f"为以下宠物相关内容生成一个简洁的摘要：{content_request.prompt}。摘要长度约{content_request.length or 100}字。"
                else:
                    raise HTTPException(status_code=400, detail="不支持的内容类型")
                
                messages = [
                    {"role": "system", "content": "你是一个专业的宠物内容创作者，帮助用户生成高质量的宠物相关内容。"},
                    {"role": "user", "content": prompt}
                ]
                
                response = client.chat.completions.create(
                    model="glm-4",
                    messages=messages,
                    max_tokens=content_request.length or 300,
                    temperature=0.8
                )
                
                generated_content = response.choices[0].message.content
            except Exception as zhipu_error:
                # 智谱AI调用失败，回退到OpenAI
                if OPENAI_API_KEY and OPENAI_API_KEY != "":
                    client = openai.OpenAI(api_key=OPENAI_API_KEY)
                    
                    if content_request.content_type == "title":
                        prompt = f"为以下宠物相关内容生成一个吸引人的中文标题：{content_request.prompt}。只需要返回标题，不要其他内容。"
                    elif content_request.content_type == "content":
                        prompt = f"基于以下主题生成一篇宠物相关的文章内容：{content_request.prompt}。文章长度约{content_request.length or 300}字，要求内容专业且易懂。"
                    elif content_request.content_type == "hashtags":
                        prompt = f"为以下宠物相关内容生成5-10个相关的中文标签（hashtags），使用#号开头：{content_request.prompt}。每个标签后面加空格分隔。"
                    elif content_request.content_type == "summary":
                        prompt = f"为以下宠物相关内容生成一个简洁的摘要：{content_request.prompt}。摘要长度约{content_request.length or 100}字。"
                    else:
                        raise HTTPException(status_code=400, detail="不支持的内容类型")
                    
                    messages = [
                        {"role": "system", "content": "你是一个专业的宠物内容创作者，帮助用户生成高质量的宠物相关内容。"},
                        {"role": "user", "content": prompt}
                    ]
                    
                    response = client.chat.completions.create(
                        model="gpt-3.5-turbo",
                        messages=messages,
                        max_tokens=content_request.length or 300,
                        temperature=0.8
                    )
                    
                    generated_content = response.choices[0].message.content
                else:
                    # 都不可用时使用规则引擎
                    if content_request.content_type == "title":
                        generated_content = f"关于{content_request.prompt}的精彩内容"
                    elif content_request.content_type == "hashtags":
                        generated_content = "#宠物日常 #宠物健康 #萌宠 #养宠心得"
                    elif content_request.content_type == "summary":
                        generated_content = f"这是关于{content_request.prompt}的简要总结。"
                    else:
                        generated_content = f"基于'{content_request.prompt}'生成的内容。"
        elif OPENAI_API_KEY and OPENAI_API_KEY != "":
            # 使用外部AI服务
            client = openai.OpenAI(api_key=OPENAI_API_KEY)
            
            # 根据请求类型生成不同类型的内容
            if content_request.content_type == "title":
                prompt = f"为以下宠物相关内容生成一个吸引人的中文标题：{content_request.prompt}。只需要返回标题，不要其他内容。"
            elif content_request.content_type == "content":
                prompt = f"基于以下主题生成一篇宠物相关的文章内容：{content_request.prompt}。文章长度约{content_request.length or 300}字，要求内容专业且易懂。"
            elif content_request.content_type == "hashtags":
                prompt = f"为以下宠物相关内容生成5-10个相关的中文标签（hashtags），使用#号开头：{content_request.prompt}。每个标签后面加空格分隔。"
            elif content_request.content_type == "summary":
                prompt = f"为以下宠物相关内容生成一个简洁的摘要：{content_request.prompt}。摘要长度约{content_request.length or 100}字。"
            else:
                raise HTTPException(status_code=400, detail="不支持的内容类型")
            
            messages = [
                {"role": "system", "content": "你是一个专业的宠物内容创作者，帮助用户生成高质量的宠物相关内容。"},
                {"role": "user", "content": prompt}
            ]
            
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=messages,
                max_tokens=content_request.length or 300,
                temperature=0.8
            )
            
            generated_content = response.choices[0].message.content
        else:
            # 使用规则引擎生成简单内容
            if content_request.content_type == "title":
                generated_content = f"关于{content_request.prompt}的精彩内容"
            elif content_request.content_type == "hashtags":
                generated_content = "#宠物日常 #宠物健康 #萌宠 #养宠心得"
            elif content_request.content_type == "summary":
                generated_content = f"这是关于{content_request.prompt}的简要总结。"
            else:
                generated_content = f"基于'{content_request.prompt}'生成的内容。"
        
        return success_response(
            data={
                "content": generated_content,
                "type": content_request.content_type
            },
            message="内容生成成功"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI内容生成错误: {str(e)}")


@router.get("/preset-questions")
async def get_preset_questions(category: str = None, current_user: models.User = Depends(get_current_user)):
    """
    获取预设问题列表
    """
    questions = []
    
    # 预设问题库
    preset_questions = {
        "health": [
            "我的猫咪总是拉肚子怎么办？",
            "狗狗呕吐是什么原因？",
            "如何判断宠物是否生病？",
            "宠物发烧了怎么处理？",
            "宠物皮肤病怎么预防？"
        ],
        "behavior": [
            "狗狗总是乱叫怎么训练？",
            "猫咪喜欢咬人怎么办？",
            "如何训练宠物定点上厕所？",
            "宠物拆家怎么解决？",
            "怎样让宠物更听话？"
        ],
        "diet": [
            "宠物可以吃人类的食物吗？",
            "如何选择合适的宠物食品？",
            "宠物每天应该喂多少次？",
            "哪些食物对宠物有害？",
            "宠物挑食怎么办？"
        ],
        "training": [
            "如何训练宠物基本指令？",
            "宠物社会化训练怎么做？",
            "幼宠什么时候开始训练最好？",
            "训练宠物需要注意什么？",
            "如何纠正宠物不良行为？"
        ]
    }
    
    if category and category in preset_questions:
        # 返回指定分类的问题
        questions.extend([
            {"id": f"{category}_{i}", "question": q, "category": category}
            for i, q in enumerate(preset_questions[category][:10])
        ])
    else:
        # 返回所有分类的热门问题
        for cat, cat_questions in preset_questions.items():
            questions.extend([
                {"id": f"{cat}_{i}", "question": q, "category": cat}
                for i, q in enumerate(cat_questions[:5])
            ])
    
    return success_response(data={"questions": questions}, message="获取预设问题成功")


@router.get("/conversations")
async def get_user_conversations(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取用户AI对话历史列表
    """
    conversations = db.query(models.AIConversation).filter(
        models.AIConversation.user_id == current_user.id
    ).order_by(models.AIConversation.updated_at.desc()).all()
    
    conversation_list = []
    for conv in conversations:
        conversation_list.append({
            "conversation_id": conv.conversation_id,
            "title": conv.title,
            "created_at": conv.created_at.isoformat(),
            "updated_at": conv.updated_at.isoformat(),
            "message_count": len(conv.messages)
        })
    
    return success_response(
        data={"conversations": conversation_list},
        message="获取对话历史成功"
    )


@router.get("/conversation/{conversation_id}")
async def get_conversation_detail(
    conversation_id: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    获取特定对话的详细信息
    """
    # 获取对话记录
    conversation = db.query(models.AIConversation).filter(
        models.AIConversation.conversation_id == conversation_id,
        models.AIConversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail="对话不存在或无权访问")
    
    # 获取对话消息
    messages = db.query(models.AIMessage).filter(
        models.AIMessage.conversation_id == conversation.id
    ).order_by(models.AIMessage.created_at.asc()).all()
    
    message_list = []
    for msg in messages:
        message_list.append({
            "id": msg.id,
            "sender": msg.sender,
            "content": msg.content,
            "created_at": msg.created_at.isoformat()
        })
    
    return success_response(
        data={
            "conversation": {
                "conversation_id": conversation.conversation_id,
                "title": conversation.title,
                "created_at": conversation.created_at.isoformat(),
                "updated_at": conversation.updated_at.isoformat(),
                "messages": message_list
            }
        },
        message="获取对话详情成功"
    )


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(database.get_db)
):
    """
    删除用户对话记录
    """
    try:
        # 获取对话记录
        conversation = db.query(models.AIConversation).filter(
            models.AIConversation.conversation_id == conversation_id,
            models.AIConversation.user_id == current_user.id
        ).first()
        
        if not conversation:
            raise HTTPException(status_code=404, detail="对话不存在或无权删除")
        
        # 删除相关的消息记录
        db.query(models.AIMessage).filter(
            models.AIMessage.conversation_id == conversation.id
        ).delete()
        
        # 删除对话记录
        db.delete(conversation)
        db.commit()
        
        return success_response(
            data={},
            message="对话删除成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除对话失败: {str(e)}")