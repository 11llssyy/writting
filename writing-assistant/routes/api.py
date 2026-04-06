"""
API路由模块
处理用户和项目的CRUD操作，统一AI上下文传递
"""
from flask import Blueprint, request, jsonify, session, send_file, Response
from datetime import datetime
import json

from json_dao import UserDAO, ProjectDAO, ContentDAO, with_user_dao, with_project_dao, with_content_dao, dict_to_user, dict_to_project, dicts_to_projects
from json_storage import UserTemplateStorage, WritingTemplateStorage
from ai_service import sync_generate_topic, sync_analyze_content, sync_evaluate_article, sync_health_check, sync_test_connection, sync_generate_suggestions, sync_generate_stage_suggestions
from scoring_service import ScoringService
from ai_service import AIService

# 创建API蓝图
api_bp = Blueprint('api', __name__, url_prefix='/api')

def success_response(data=None, message="操作成功"):
    """成功响应"""
    return jsonify({
        'success': True,
        'data': data,
        'message': message
    })

def error_response(message="操作失败", code=400):
    """错误响应"""
    return jsonify({
        'success': False,
        'message': message
    }), code

def get_user_ai_settings(user_id: int) -> dict:
    """从用户配置中读取AI设置"""
    from json_storage import UserStorage
    
    user = UserStorage.get_user_by_id(user_id)
    if not user:
            return {
        'provider': 'Ollama',  # 默认使用Ollama
        'model': 'qwen3:0.6b',
        'api_key': '',
        'base_url': 'localhost:11434'
    }
    
    # 如果用户没有设置AI配置，使用默认值
    provider = user.get('ai_provider', 'Ollama')
    model = user.get('ai_model', 'qwen3:0.6b')
    base_url = user.get('ai_base_url', 'localhost:11434')
    
    return {
        'provider': provider,
        'model': model,
        'api_key': user.get('ai_api_key', ''),
        'base_url': base_url
    }

def build_ai_context(user, project=None, extra_context=None) -> dict:
    """构建AI上下文信息"""
    context = {
        'grade': user.get('grade', '') if user else '',
        'subject': user.get('subject', '') if user else '',
        'topic': project.get('topic', '') if project else '',
        'article_type': project.get('article_type', '') if project else '',
        'requirement': ''
    }
    
    if extra_context:
        context.update(extra_context)
    
    return context

@api_bp.route('/health', methods=['GET'])
def health_check():
    """健康检查"""
    try:
        ai_status = sync_health_check()
        return jsonify({
            'status': 'healthy',
            'ai_service': ai_status,
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        return error_response(f"健康检查失败: {str(e)}", 500)

# 用户管理API
@api_bp.route('/auth/register', methods=['POST'])
def register():
    """用户注册"""
    try:
        data = request.get_json()
        if not data:
            return error_response("请求数据不能为空", 400)
        
        username = data.get('username', '').strip()
        password = data.get('password', '')
        confirm_password = data.get('confirmPassword', '')
        grade = data.get('grade', '')
        subject = data.get('subject', '')
        
        # 验证必填字段
        if not username:
            return error_response("用户名不能为空")
        
        if not password:
            return error_response("密码不能为空")
        
        if not confirm_password:
            return error_response("确认密码不能为空")
        
        if password != confirm_password:
            return error_response("两次输入的密码不一致")
        
        if not grade:
            return error_response("年级不能为空")
        
        if not subject:
            return error_response("学科不能为空")
        
        # 验证密码强度
        from auth_utils import validate_password_strength
        is_valid, message = validate_password_strength(password)
        if not is_valid:
            return error_response(message)
        
        # 检查用户名是否已存在
        @with_user_dao
        def _check_user_exists(dao):
            return dao.get_user_by_username(username)
        
        existing_user = _check_user_exists()
        if existing_user:
            return error_response("用户名已存在，请选择其他用户名")
        
        # 创建新用户
        @with_user_dao
        def _create_user(dao):
            return dao.create_user(username, password, grade, subject)
        
        new_user = _create_user()
        
        if new_user:
            return success_response({
                'user_id': new_user['id'],
                'username': new_user['username'],
                'grade': new_user['grade'],
                'subject': new_user['subject']
            }, "注册成功")
        else:
            return error_response("注册失败，请稍后重试", 500)
        
    except Exception as e:
        return error_response(f"注册失败: {str(e)}", 500)

@api_bp.route('/auth/login', methods=['POST'])
def login():
    """用户登录"""
    try:
        data = request.get_json()
        if not data:
            return error_response("请求数据不能为空", 400)
        
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        # 验证必填字段
        if not username:
            return error_response("用户名不能为空")
        
        if not password:
            return error_response("密码不能为空")
        
        # 查找用户
        @with_user_dao
        def _get_user(dao):
            return dao.get_user_by_username(username)
        
        user = _get_user()
        if not user:
            return error_response("用户名或密码错误")
        
        # 验证密码
        from auth_utils import verify_password
        if not verify_password(password, user['password_hash']):
            return error_response("用户名或密码错误")
        
        # 设置会话
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['grade'] = user.get('grade', '')
        session['subject'] = user.get('subject', '')
        
        # 确定重定向URL
        redirect_url = request.args.get('next') or '/projects'
        
        return success_response({
            'user_id': user['id'],
            'username': user['username'],
            'grade': user.get('grade', ''),
            'subject': user.get('subject', ''),
            'redirect_url': redirect_url
        }, "登录成功")
        
    except Exception as e:
        return error_response(f"登录失败: {str(e)}", 500)

@api_bp.route('/auth/logout', methods=['POST'])
def logout():
    """用户登出"""
    try:
        # 清除会话
        session.clear()
        
        return success_response(message="登出成功")
        
    except Exception as e:
        return error_response(f"登出失败: {str(e)}", 500)

@api_bp.route('/users/current', methods=['GET'])
def get_current_user():
    """获取当前用户信息"""
    # 检查登录状态
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    
    user_id = session.get('user_id')
    
    try:
        @with_user_dao
        def _get_user(dao):
            user = dao.get_user_by_id(user_id)
            return user  # JSON DAO直接返回字典
        
        user_data = _get_user()
        
        if not user_data:
            return error_response("用户不存在", 404)
        
        return success_response(user_data)
        
    except Exception as e:
        return error_response(f"获取用户信息失败: {str(e)}", 500)

@api_bp.route('/users/settings', methods=['PUT'])
def update_user_settings():
    """更新用户设置"""
    # 检查登录状态
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    
    user_id = session.get('user_id')
    
    try:
        data = request.get_json()
        grade = data.get('grade')
        subject = data.get('subject')
        ai_provider = data.get('ai_provider', '')
        ai_model = data.get('ai_model', '')
        ai_api_key = data.get('ai_api_key', '')
        ai_base_url = data.get('ai_base_url', '')
        
        if not grade or not subject:
            return error_response("年级和学科不能为空")
        
        @with_user_dao
        def _update_user(dao):
            user = dao.update_user(user_id, 
                                 grade=grade, 
                                 subject=subject,
                                 ai_provider=ai_provider,
                                 ai_model=ai_model,
                                 ai_api_key=ai_api_key,
                                 ai_base_url=ai_base_url)
            return user  # JSON DAO直接返回字典
        
        user_data = _update_user()
        
        if not user_data:
            return error_response("用户不存在", 404)
        
        return success_response(user_data, "设置更新成功")
        
    except Exception as e:
        return error_response(f"更新设置失败: {str(e)}", 500)

@api_bp.route('/users/ai-settings', methods=['PUT'])
def update_user_ai_settings():
    """更新用户AI设置"""
    # 检查登录状态
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    
    user_id = session.get('user_id')
    
    try:
        data = request.get_json()
        ai_provider = data.get('ai_provider', '')
        ai_model = data.get('ai_model', '')
        ai_api_key = data.get('ai_api_key', '')
        ai_base_url = data.get('ai_base_url', '')
        
        @with_user_dao
        def _update_user_ai(dao):
            user = dao.get_user_by_id(user_id)
            if not user:
                return None
            
            # 保存更新 - 直接传递字段而不是整个user对象
            updated_user = dao.update_user(user_id, 
                ai_provider=ai_provider,
                ai_model=ai_model,
                ai_api_key=ai_api_key,
                ai_base_url=ai_base_url
            )
            return updated_user
        
        updated_user = _update_user_ai()
        if not updated_user:
            return error_response("用户不存在", 404)
        
        return success_response({
            'ai_provider': updated_user.get('ai_provider', ''),
            'ai_model': updated_user.get('ai_model', ''),
            'ai_base_url': updated_user.get('ai_base_url', '')
        }, "AI设置更新成功")
        
    except Exception as e:
        return error_response(f"更新AI设置失败: {str(e)}", 500)

@api_bp.route('/users/ai-settings', methods=['GET'])
def get_user_ai_settings_api():
    """获取用户AI设置"""
    # 检查登录状态
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    
    user_id = session.get('user_id')
    
    try:
        ai_settings = get_user_ai_settings(user_id)
        return success_response(ai_settings)
        
    except Exception as e:
        return error_response(f"获取AI设置失败: {str(e)}", 500)

# 写作模板API
@api_bp.route('/templates', methods=['GET'])
def get_templates():
    """获取用户可用的写作模板列表（系统 + 用户自定义）"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    try:
        templates = UserTemplateStorage.get_available_for_user(user_id)
        return success_response(templates)
    except Exception as e:
        return error_response(f"获取模板列表失败: {str(e)}", 500)

@api_bp.route('/templates/<int:template_id>', methods=['GET'])
def get_template(template_id):
    """根据ID获取单个模板详情"""
    try:
        template = WritingTemplateStorage.get_by_id(template_id)
        if not template:
            return error_response("模板不存在", 404)
        return success_response(template)
    except Exception as e:
        return error_response(f"获取模板失败: {str(e)}", 500)

@api_bp.route('/templates', methods=['POST'])
def create_template():
    """创建用户自定义写作模板"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    try:
        data = request.get_json()
        if not data:
            return error_response("请求数据不能为空", 400)
        name = (data.get('name') or '').strip()
        if not name:
            return error_response("模板名称不能为空", 400)
        category = (data.get('category') or '自定义').strip()
        brainstorm_hint = (data.get('brainstorm_hint') or '').strip()
        outline_hint = (data.get('outline_hint') or '').strip()
        writing_hint = (data.get('writing_hint') or '').strip()
        ss = data.get('structure_sections')
        if isinstance(ss, list):
            structure_sections = [str(s).strip() for s in ss if str(s).strip()]
        elif isinstance(ss, str) and ss.strip():
            structure_sections = [s.strip() for s in ss.split('\n') if s.strip()]
        else:
            structure_sections = []
        item = UserTemplateStorage.create(
            user_id=user_id,
            name=name,
            category=category,
            brainstorm_hint=brainstorm_hint,
            outline_hint=outline_hint,
            writing_hint=writing_hint,
            structure_sections=structure_sections
        )
        return success_response(item, "模板创建成功")
    except Exception as e:
        return error_response(f"创建模板失败: {str(e)}", 500)

@api_bp.route('/templates/<int:template_id>', methods=['PUT'])
def update_template(template_id):
    """更新用户自定义模板"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    try:
        data = request.get_json()
        if not data:
            return error_response("请求数据不能为空", 400)
        from json_storage import USER_TEMPLATE_ID_START
        if template_id < USER_TEMPLATE_ID_START:
            return error_response("系统模板不可修改", 403)
        update_data = {}
        for k in ('name', 'category', 'brainstorm_hint', 'outline_hint', 'writing_hint'):
            if k in data:
                update_data[k] = (data[k] or '').strip()
        ss = data.get('structure_sections')
        if ss is not None:
            if isinstance(ss, list):
                update_data['structure_sections'] = [str(s).strip() for s in ss if str(s).strip()]
            elif isinstance(ss, str):
                update_data['structure_sections'] = [s.strip() for s in ss.split('\n') if s.strip()]
        item = UserTemplateStorage.update(
            template_id=template_id,
            user_id=user_id,
            **update_data
        )
        if not item:
            return error_response("模板不存在或无权修改", 404)
        return success_response(item, "模板更新成功")
    except Exception as e:
        return error_response(f"更新模板失败: {str(e)}", 500)

@api_bp.route('/templates/<int:template_id>', methods=['DELETE'])
def delete_template(template_id):
    """删除用户自定义模板"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    try:
        from json_storage import USER_TEMPLATE_ID_START
        if template_id < USER_TEMPLATE_ID_START:
            return error_response("系统模板不可删除", 403)
        ok = UserTemplateStorage.delete(template_id=template_id, user_id=user_id)
        if not ok:
            return error_response("模板不存在或无权删除", 404)
        return success_response(None, "模板已删除")
    except Exception as e:
        return error_response(f"删除模板失败: {str(e)}", 500)

# 项目管理API
@api_bp.route('/projects', methods=['POST'])
def create_project():
    """创建写作项目"""
    # 检查登录状态
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    
    user_id = session.get('user_id')
    
    try:
        data = request.get_json()
        if not data:
            return error_response("请求数据不能为空", 400)
        
        # 调试日志
        print(f"创建项目请求数据: {data}")
        
        title = data.get('title')
        article_type = data.get('article_type')
        subject = data.get('subject')
        topic_mode = data.get('topic_mode', 'custom')
        custom_topic = data.get('custom_topic', '')
        
        # 验证必填字段
        if not title or not title.strip():
            return error_response("项目标题不能为空")
        
        if not article_type or not article_type.strip():
            return error_response("文章类型不能为空")
        
        if not subject or not subject.strip():
            return error_response("学科不能为空")
        
        # 获取用户信息
        @with_user_dao
        def _get_user(dao):
            return dao.get_user_by_id(user_id)
        
        user = _get_user()
        if not user:
            return error_response("用户不存在", 404)
        
        # 生成或使用自定义题目
        if topic_mode == 'ai_generated':
            # 如果前端已经生成了题目并通过custom_topic传递，直接使用
            if custom_topic and custom_topic.strip():
                topic = custom_topic
                print(f"使用前端已生成的AI题目: {topic}")
            else:
                # 前端没有生成题目，后端生成
                try:
                    # 获取用户AI设置
                    user_ai_settings = get_user_ai_settings(user_id)
                    print(f"AI设置: {user_ai_settings}")
                    
                    # 检查AI设置是否完整
                    if not user_ai_settings.get('provider') or not user_ai_settings.get('model'):
                        return error_response("AI生成题目需要先配置AI设置（供应商和模型）。请在首页配置AI设置后再试，或选择自定义题目模式。")
                    
                    topic = sync_generate_topic(
                        grade=user.get('grade'),
                        subject=subject,
                        article_type=article_type,
                        user_settings=user_ai_settings
                    )
                    print(f"后端生成的题目: {topic}")
                except Exception as e:
                    print(f"AI生成题目失败: {str(e)}")
                    return error_response(f"AI生成题目失败: {str(e)}")
        else:
            topic = custom_topic
            if not topic or not topic.strip():
                return error_response("自定义题目不能为空")
        
        # 验证题目
        if not topic or not topic.strip():
            return error_response("题目不能为空")
        
        template_id = data.get('template_id')
        if template_id is not None:
            try:
                template_id = int(template_id)
            except (TypeError, ValueError):
                template_id = None
        
        print(f"创建项目参数: user_id={user_id}, title={title}, topic={topic}, article_type={article_type}, subject={subject}, grade={user.get('grade')}, template_id={template_id}")
        
        # 创建项目
        @with_project_dao
        def _create_project(dao):
            project = dao.create_project(user_id, title, topic, article_type, subject, user.get('grade', '初中'), template_id=template_id)
            return project  # JSON DAO直接返回字典
        
        project_data = _create_project()
        print(f"创建的项目: {project_data}")
        
        # 若选择了模板且模板有 structure_sections，注入正文结构骨架
        if template_id:
            try:
                tpl = WritingTemplateStorage.get_by_id(template_id)
                if tpl and tpl.get('structure_sections'):
                    from json_storage import _structure_skeleton
                    skeleton = _structure_skeleton(tpl['structure_sections'])
                    if skeleton:
                        from json_storage import ProjectStorage
                        ProjectStorage.update_project(
                            project_data['id'],
                            writing_content=skeleton,
                            word_count=len(skeleton.replace(' ', '').replace('\n', ''))
                        )
                        project_data['writing_content'] = skeleton
                        project_data['word_count'] = len(skeleton.replace(' ', '').replace('\n', ''))
            except Exception as skel_err:
                print(f"[结构骨架] 注入失败: {skel_err}")
        
        # 方案B：新建项目自动加入内容库
        try:
            @with_content_dao
            def _sync_new(dao):
                return dao.create_item(user_id,
                    title=project_data.get('title', '') or project_data.get('topic', '未命名')[:80],
                    content=json.dumps({'brainstorm': '', 'outline': '', 'writing': ''}, ensure_ascii=False),
                    status='draft', source_project_id=project_data['id'])
            _sync_new()
        except Exception as sync_err:
            print(f"[内容库同步] 新建项目同步失败: {sync_err}")
        
        return success_response(project_data, "项目创建成功")
        
    except Exception as e:
        print(f"创建项目异常: {str(e)}")
        import traceback
        traceback.print_exc()
        return error_response(f"创建项目失败: {str(e)}", 500)

@api_bp.route('/projects', methods=['GET'])
def get_projects():
    """获取项目列表"""
    # 检查登录状态
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    
    user_id = session.get('user_id')
    
    try:
        status = request.args.get('status')
        
        @with_project_dao
        def _get_projects(dao):
            projects = dao.get_projects_by_user(user_id, status)
            return projects  # JSON DAO直接返回字典列表
        
        projects_data = _get_projects()
        
        return success_response(projects_data)
        
    except Exception as e:
        return error_response(f"获取项目列表失败: {str(e)}", 500)

@api_bp.route('/projects/<int:project_id>', methods=['GET'])
def get_project(project_id):
    """获取项目详情"""
    # 检查登录状态
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    
    user_id = session.get('user_id')
    
    try:
        @with_project_dao
        def _get_project(dao):
            project = dao.get_project_by_id(project_id)
            if project and project.get('user_id') == user_id:
                return project  # JSON DAO直接返回字典
            return None
        
        project_data = _get_project()
        
        if not project_data:
            return error_response("项目不存在", 404)
        
        return success_response(project_data)
        
    except Exception as e:
        return error_response(f"获取项目详情失败: {str(e)}", 500)

@api_bp.route('/projects/<int:project_id>', methods=['PUT'])
def update_project(project_id):
    """更新项目"""
    # 检查登录状态
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    
    user_id = session.get('user_id')
    
    try:
        data = request.get_json()
        
        @with_project_dao
        def _update_project(dao):
            # 验证项目所有权
            project = dao.get_project_by_id(project_id)
            if not project or project.get('user_id') != user_id:
                return None, None
            old_word_count = project.get('word_count', 0) if 'writing_content' in data else None
            
            # 更新内容
            for field in ['brainstorm_content', 'outline_content', 'writing_content']:
                if field in data:
                    dao.update_project_content(project_id, field, data[field])
            
            # 更新状态
            if 'status' in data:
                dao.update_project_status(project_id, data['status'])
            
            # 更新评分
            if 'stage_ratings' in data:
                stage_ratings = data['stage_ratings']
                # 计算总分：将星级评分(1-5)转换为百分制(20-100)
                valid_ratings = [rating for rating in stage_ratings.values() if rating > 0]
                if valid_ratings:
                    avg_star_rating = sum(valid_ratings) / len(valid_ratings)
                    overall_score = int(avg_star_rating * 20)  # 1星=20分, 5星=100分
                else:
                    overall_score = 0
                dao.save_scores(project_id, overall_score, stage_ratings)
            
            # 返回更新后的项目
            updated_project = dao.get_project_by_id(project_id)
            return old_word_count, updated_project
        
        old_wc, project_data = _update_project()
        
        if not project_data:
            return error_response("项目不存在", 404)
        
        # 写作统计：记录字数变化
        if old_wc is not None:
            new_wc = project_data.get('word_count', 0)
            delta = new_wc - old_wc
            if delta != 0:
                try:
                    from json_storage import WritingDailyStatsStorage
                    today = datetime.now().strftime('%Y-%m-%d')
                    WritingDailyStatsStorage.add_words(user_id, today, delta)
                except Exception as stat_err:
                    print(f"[写作统计] 记录失败: {stat_err}")
        
        # 方案B：写作项目自动同步到内容库
        try:
            content_json = json.dumps({
                'brainstorm': project_data.get('brainstorm_content', ''),
                'outline': project_data.get('outline_content', ''),
                'writing': project_data.get('writing_content', '')
            }, ensure_ascii=False)
            title = project_data.get('title', '') or project_data.get('topic', '未命名')[:80]
            @with_content_dao
            def _sync_content(dao):
                existing = dao.get_item_by_project(user_id, project_id)
                if existing:
                    return dao.update_item(existing['id'], user_id,
                        title=title, content=content_json,
                        status=project_data.get('status', 'draft'))
                return dao.create_item(user_id, title, content_json,
                    status=project_data.get('status', 'draft'),
                    source_project_id=project_id)
            _sync_content()
        except Exception as sync_err:
            print(f"[内容库同步] 项目 {project_id} 同步失败: {sync_err}")
        
        return success_response(project_data, "项目更新成功")
        
    except Exception as e:
        return error_response(f"更新项目失败: {str(e)}", 500)

@api_bp.route('/projects/<int:project_id>', methods=['DELETE'])
def delete_project(project_id):
    """删除项目"""
    # 检查登录状态
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    
    user_id = session.get('user_id')
    
    try:
        @with_project_dao
        def _delete_project(dao):
            # 验证项目所有权
            project = dao.get_project_by_id(project_id)
            if not project or project.get('user_id') != user_id:
                return False
            
            return dao.delete_project(project_id)
        
        success = _delete_project()
        
        if not success:
            return error_response("项目不存在", 404)
        
        return success_response(message="项目删除成功")
        
    except Exception as e:
        return error_response(f"删除项目失败: {str(e)}", 500)

# AI功能API
@api_bp.route('/ai/generate-topic', methods=['POST'])
def generate_topic():
    """生成写作题目"""
    try:
        # 检查用户登录状态
        user_id = session.get('user_id')
        if not user_id:
            return error_response("请先登录", 401)
        
        data = request.get_json()
        grade = data.get('grade')
        subject = data.get('subject')
        article_type = data.get('article_type')
        requirement = data.get('requirement', '')
        
        if not grade or not subject or not article_type:
            return error_response("年级、学科和文章类型不能为空")
        
        # 获取用户AI设置
        user_ai_settings = get_user_ai_settings(user_id)
        
        # 生成题目
        topic = sync_generate_topic(
            grade=grade,
            subject=subject,
            article_type=article_type,
            user_settings=user_ai_settings,
            requirement=requirement
        )
        
        return success_response({'topic': topic})
        
    except Exception as e:
        return error_response(f"生成题目失败: {str(e)}", 500)

@api_bp.route('/ai/analyze', methods=['POST'])
def analyze_content():
    """分析写作内容"""
    # 检查登录状态
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    
    user_id = session.get('user_id')
    
    try:
        data = request.get_json()
        content = data.get('content')
        stage = data.get('stage', 'writing')
        project_id = data.get('project_id')
        
        # 允许空内容，给出最低评分
        if not content:
            content = ""  # 空内容处理
        
        # 获取用户信息
        @with_user_dao
        def _get_user_data(dao):
            user = dao.get_user_by_id(user_id)
            return user  # JSON DAO直接返回字典
        
        user_data = _get_user_data()
        if not user_data:
            return error_response("用户不存在", 404)
        
        # 获取项目信息
        project_data = None
        if project_id:
            @with_project_dao
            def _get_project_data(dao):
                proj = dao.get_project_by_id(project_id)
                return proj if proj and proj.get('user_id') == user_id else None
            
            project_data = _get_project_data()
        
        # 构建AI上下文 - 优先使用项目的年级和学科信息
        if project_data:
            # 使用项目的年级和学科信息
            context = {
                'grade': project_data.get('grade', user_data['grade']),
                'subject': project_data.get('subject', user_data['subject']),
                'content': content,
                'stage': stage,
                'topic': project_data['topic'],
                'article_type': project_data['article_type'],
                'title': project_data['title']
            }
        else:
            # 没有项目信息时使用用户设置
            context = {
                'grade': user_data['grade'],
                'subject': user_data['subject'],
                'content': content,
                'stage': stage
            }
        
        # 获取用户AI设置
        user_ai_settings = get_user_ai_settings(user_id)
        
        # 分析内容
        analysis = sync_analyze_content(
            content=content,
            stage=stage,
            context=context,
            user_settings=user_ai_settings
        )
        
        # 保存反馈到项目
        if project_id:
            @with_project_dao
            def _save_feedback(dao):
                project = dao.get_project_by_id(project_id)
                if project and project.get('user_id') == user_id:
                    # 更新项目的反馈信息
                    feedback_data = json.loads(project.get('ai_feedback', '{}') or '{}')
                    feedback_data[f'{stage}_analysis'] = analysis
                    # 使用DAO更新项目
                    dao.save_ai_feedback(project_id, feedback_data)
                    return True
                return False
            
            _save_feedback()
        
        return success_response(analysis)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error_response(f"分析内容失败: {str(e)}", 500)

@api_bp.route('/ai/evaluate', methods=['POST'])
def evaluate_article():
    """评估文章质量"""
    # 检查登录状态
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    
    user_id = session.get('user_id')
    
    try:
        data = request.get_json()
        content = data.get('content')
        project_id = data.get('project_id')
        
        if not content:
            return error_response("内容不能为空")
        
        # 获取用户信息
        @with_user_dao
        def _get_user_data(dao):
            user = dao.get_user_by_id(user_id)
            return user  # JSON DAO直接返回字典
        
        user_data = _get_user_data()
        if not user_data:
            return error_response("用户不存在", 404)
        
        # 获取项目信息
        project_data = None
        if project_id:
            @with_project_dao
            def _get_project_data(dao):
                proj = dao.get_project_by_id(project_id)
                return proj if proj and proj.get('user_id') == user_id else None
            
            project_data = _get_project_data()
        
        # 构建AI上下文 - 优先使用项目的年级和学科信息
        if project_data:
            # 使用项目的年级和学科信息
            context = {
                'grade': project_data.get('grade', user_data.get('grade', '')),
                'subject': project_data.get('subject', user_data.get('subject', '')),
                'content': content,
                'evaluation_type': 'comprehensive',
                'topic': project_data.get('topic', ''),
                'article_type': project_data.get('article_type', ''),
                'title': project_data.get('title', '')
            }
        else:
            # 没有项目信息时使用用户设置
            context = {
                'grade': user_data.get('grade', ''),
                'subject': user_data.get('subject', ''),
                'content': content,
                'evaluation_type': 'comprehensive'
            }
        
        # 获取用户AI设置
        user_ai_settings = get_user_ai_settings(user_id)
        
        # 评估文章
        evaluation = sync_evaluate_article(
            content=content,
            context=context,
            user_settings=user_ai_settings
        )
        
        # 保存评估结果到项目
        if project_id:
            @with_project_dao
            def _save_scores(dao):
                project = dao.get_project_by_id(project_id)
                if project and project.get('user_id') == user_id:
                    # 更新项目的评估信息
                    scores_str = project.get('scores', '{}')
                    if not scores_str or scores_str.strip() == '':
                        scores_str = '{}'
                    scores_data = json.loads(scores_str)
                    scores_data['ai_evaluation'] = evaluation
                    # 使用DAO更新项目
                    dao.save_scores(project_id, 0, scores_data)
                    return True
                return False
            
            _save_scores()
        
        return success_response(evaluation)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error_response(f"评估文章失败: {str(e)}", 500)

@api_bp.route('/ai/suggestions', methods=['POST'])
def generate_suggestions():
    """生成写作建议"""
    # 检查登录状态
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    
    user_id = session.get('user_id')
    
    try:
        data = request.get_json()
        content = data.get('content', '')
        stage = data.get('stage', 'writing')
        topic = data.get('topic', '')
        grade = data.get('grade', '初中')
        subject = data.get('subject', '语文')
        project_id = data.get('project_id')
        
        # 获取用户信息
        @with_user_dao
        def _get_user_data(dao):
            user = dao.get_user_by_id(user_id)
            return user  # JSON DAO直接返回字典
        
        user_data = _get_user_data()
        if not user_data:
            return error_response("用户不存在", 404)
        
        # 获取项目信息
        project_data = None
        if project_id:
            @with_project_dao
            def _get_project_data(dao):
                proj = dao.get_project_by_id(project_id)
                return proj if proj and proj.get('user_id') == user_id else None
            
            project_data = _get_project_data()
        
        # 获取完整内容和当前阶段文本
        full_content = data.get('full_content', {})
        current_stage_text = data.get('current_stage_text', stage)
        
        # 构建AI上下文 - 优先使用项目的年级和学科信息
        if project_data:
            # 使用项目的年级和学科信息
            context = {
                'grade': project_data.get('grade', user_data['grade']),
                'subject': project_data.get('subject', user_data['subject']),
                'content': content,
                'stage': stage,
                'topic': project_data['topic'],
                'article_type': project_data['article_type'],
                'title': project_data['title'],
                'full_content': full_content,
                'current_stage_text': current_stage_text
            }
        else:
            # 没有项目信息时使用传入参数或用户设置
            context = {
                'grade': grade or user_data['grade'],
                'subject': subject or user_data['subject'],
                'content': content,
                'stage': stage,
                'topic': topic,
                'full_content': full_content,
                'current_stage_text': current_stage_text
            }
        
        # 获取用户AI设置
        user_ai_settings = get_user_ai_settings(user_id)
        
        # 生成阶段特定的建议
        suggestions = sync_generate_stage_suggestions(
            content=content,
            stage=stage,
            context=context,
            user_settings=user_ai_settings
        )
        
        return success_response(suggestions)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error_response(f"生成建议失败: {str(e)}", 500)

# AI配置相关API
@api_bp.route('/ai/models/ollama', methods=['GET'])
def get_ollama_models():
    """获取Ollama模型列表"""
    try:
        # 导入Ollama工具
        import sys
        import os
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'llm-api'))
        
        from ollama_utils import OllamaManager
        
        # 获取自定义base_url
        custom_base_url = request.args.get('base_url')
        
        if custom_base_url:
            ollama_manager = OllamaManager(base_url=custom_base_url)
        else:
            ollama_manager = OllamaManager()
            
        if not ollama_manager.is_server_running():
            return error_response("Ollama服务器未运行")
        
        models = ollama_manager.get_locally_available_models()
        return success_response(models)
        
    except ImportError:
        return error_response("Ollama工具未安装")
    except Exception as e:
        return error_response(f"获取Ollama模型失败: {str(e)}")

@api_bp.route('/ai/models/lmstudio', methods=['GET'])
def get_lmstudio_models():
    """获取LM Studio模型列表"""
    try:
        # 导入LM Studio工具
        import sys
        import os
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'llm-api'))
        
        from lmstudio_utils import LMStudioManager
        
        # 获取自定义base_url
        custom_base_url = request.args.get('base_url')
        
        if custom_base_url:
            lmstudio_manager = LMStudioManager(base_url=custom_base_url)
        else:
            lmstudio_manager = LMStudioManager()
            
        if not lmstudio_manager.is_server_running():
            return error_response("LM Studio服务器未运行")
        
        models = lmstudio_manager.get_model_names()
        return success_response(models)
        
    except ImportError:
        return error_response("LM Studio工具未安装")
    except Exception as e:
        return error_response(f"获取LM Studio模型失败: {str(e)}")

@api_bp.route('/ai/test', methods=['POST'])
def test_ai_connection():
    """测试AI连接"""
    try:
        data = request.get_json()
        user_settings = {
            'provider': data.get('provider'),
            'model': data.get('model'),
            'api_key': data.get('api_key'),
            'base_url': data.get('base_url')
        }
        
        if not user_settings['provider'] or not user_settings['model']:
            return error_response("供应商和模型不能为空")
        
        # 测试连接
        success = sync_test_connection(user_settings)
        
        if success:
            return success_response({
                'model_info': {
                    'provider': user_settings['provider'],
                    'model': user_settings['model'],
                    'base_url': user_settings['base_url']
                }
            }, "AI连接测试成功")
        else:
            return error_response("AI连接测试失败")
        
    except Exception as e:
        return error_response(f"AI连接测试失败: {str(e)}")

@api_bp.route('/ai/score_article', methods=['POST'])
def score_article():
    """使用新的评分标准对文章进行评分"""
    # 检查登录状态
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    
    user_id = session.get('user_id')
    
    try:
        data = request.get_json()
        article_data = data.get('article_data', {})
        project_id = data.get('project_id')
        
        if not article_data:
            return error_response("文章数据不能为空")
        
        # 获取用户信息
        @with_user_dao
        def _get_user_data(dao):
            user = dao.get_user_by_id(user_id)
            return user
        
        user_data = _get_user_data()
        if not user_data:
            return error_response("用户不存在", 404)
        
        # 获取项目信息
        project_data = None
        if project_id:
            @with_project_dao
            def _get_project_data(dao):
                proj = dao.get_project_by_id(project_id)
                return proj if proj and proj.get('user_id') == user_id else None
            
            project_data = _get_project_data()
        
        # 获取用户AI设置
        user_ai_settings = get_user_ai_settings(user_id)
        
        # 创建AI服务实例
        ai_service = AIService()
        
        # 创建评分服务实例
        scoring_service = ScoringService(ai_service)
        
        # 使用异步评分（在同步上下文中调用）
        import asyncio
        
        async def _score_article():
            return await scoring_service.score_article(article_data, user_ai_settings)
        
        # 在新的事件循环中运行异步函数
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        if loop.is_running():
            # 如果事件循环正在运行，使用线程池
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, _score_article())
                result = future.result()
        else:
            result = loop.run_until_complete(_score_article())
        
        if result and 'scores' in result:
            return success_response({
                'scores': result['scores'],
                'stage_reasons': result.get('stage_reasons', {}),
                'summary': result.get('summary', {}),
                'timestamp': result.get('timestamp')
            }, "文章评分完成")
        else:
            return error_response("评分失败，请检查内容或AI设置")
            
    except Exception as e:
        print(f"评分错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return error_response(f"评分失败: {str(e)}", 500)

# ========== 写作统计 API ==========
@api_bp.route('/stats', methods=['GET'])
def get_writing_stats():
    """获取写作目标、日统计、总字数、今日/本周字数"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    days = int(request.args.get('days', 30))
    try:
        from json_storage import WritingGoalsStorage, WritingDailyStatsStorage
        goals_obj = WritingGoalsStorage.get_goals_by_user(user_id)
        daily_goal = goals_obj.get('daily_goal', 0) if goals_obj else 0
        weekly_goal = goals_obj.get('weekly_goal', 0) if goals_obj else 0
        daily_stats = WritingDailyStatsStorage.get_stats_by_user(user_id, days)
        today = datetime.now().strftime('%Y-%m-%d')
        today_record = next((s for s in daily_stats if s.get('date') == today), None)
        today_words = today_record.get('word_count', 0) if today_record else 0
        from datetime import timedelta
        week_start = (datetime.now() - timedelta(days=datetime.now().weekday())).strftime('%Y-%m-%d')
        week_words = sum(s.get('word_count', 0) for s in daily_stats if s.get('date', '') >= week_start)
        total_from_stats = sum(s.get('word_count', 0) for s in daily_stats)
        @with_project_dao
        def _total(dao):
            projects = dao.get_projects_by_user(user_id)
            return sum(p.get('word_count', 0) for p in projects)
        total_words = _total()
        return success_response({
            'goals': {'daily': daily_goal, 'weekly': weekly_goal},
            'today_words': today_words,
            'week_words': week_words,
            'total_words': total_words,
            'daily_stats': daily_stats
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error_response(f"获取统计失败: {str(e)}", 500)

@api_bp.route('/stats/goals', methods=['PUT'])
def update_writing_goals():
    """更新写作目标"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    try:
        data = request.get_json() or {}
        daily_goal = int(data.get('daily_goal', 0) or 0)
        weekly_goal = int(data.get('weekly_goal', 0) or 0)
        from json_storage import WritingGoalsStorage
        g = WritingGoalsStorage.set_goals(user_id, daily_goal, weekly_goal)
        return success_response({'daily_goal': g['daily_goal'], 'weekly_goal': g['weekly_goal']}, "目标已保存")
    except Exception as e:
        return error_response(f"保存目标失败: {str(e)}", 500)

# ========== 内容库 API ==========
@api_bp.route('/content', methods=['GET'])
def list_content_items():
    """获取内容库列表，支持按场景/主题/状态/关键词/标签筛选"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    scene = request.args.get('scene', '').strip() or None
    theme = request.args.get('theme', '').strip() or None
    status = request.args.get('status', '').strip() or None
    keyword = request.args.get('keyword', '').strip() or None
    tags_raw = request.args.get('tags', '')
    tags = [t.strip() for t in tags_raw.split(',') if t.strip()] if tags_raw else None
    try:
        @with_content_dao
        def _list(dao):
            return dao.get_items_by_user(user_id, scene, theme, status, keyword, tags)
        items = _list()
        return success_response(items)
    except Exception as e:
        return error_response(f"获取内容库失败: {str(e)}", 500)

@api_bp.route('/content/categories', methods=['GET'])
def get_content_categories():
    """获取用户已使用的场景、主题列表"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    try:
        @with_content_dao
        def _get(dao):
            return dao.get_user_categories(user_id)
        cats = _get()
        return success_response(cats)
    except Exception as e:
        return error_response(f"获取分类失败: {str(e)}", 500)

@api_bp.route('/content/<int:item_id>', methods=['GET'])
def get_content_item(item_id):
    """获取单个内容项"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    try:
        @with_content_dao
        def _get(dao):
            item = dao.get_item_by_id(item_id)
            if not item or item.get('user_id') != user_id:
                return None
            return item
        item = _get()
        if not item:
            return error_response("内容不存在或无权访问", 404)
        return success_response(item)
    except Exception as e:
        return error_response(f"获取内容失败: {str(e)}", 500)

@api_bp.route('/content', methods=['POST'])
def create_content_item():
    """创建内容项"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    try:
        data = request.get_json()
        if not data or not data.get('title', '').strip():
            return error_response("标题不能为空", 400)
        title = data.get('title', '').strip()
        content = data.get('content', '')
        scene = data.get('scene', '').strip()
        theme = data.get('theme', '').strip()
        status = data.get('status', 'draft') or 'draft'
        tags = data.get('tags', [])
        if isinstance(tags, list):
            tags = json.dumps(tags, ensure_ascii=False)
        source_project_id = data.get('source_project_id')
        @with_content_dao
        def _create(dao):
            return dao.create_item(
                user_id=user_id, title=title, content=content,
                scene=scene, theme=theme, status=status, tags=tags,
                source_project_id=source_project_id
            )
        item = _create()
        return success_response(item, "创建成功")
    except Exception as e:
        return error_response(f"创建失败: {str(e)}", 500)

@api_bp.route('/content/<int:item_id>', methods=['PUT'])
def update_content_item(item_id):
    """更新内容项"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    try:
        data = request.get_json()
        if not data:
            return error_response("请求数据不能为空", 400)
        updates = {}
        for k in ['title', 'content', 'scene', 'theme', 'status']:
            if k in data:
                updates[k] = data[k] if k != 'title' else (data[k] or '').strip()
        if 'tags' in data:
            t = data['tags']
            updates['tags'] = json.dumps(t, ensure_ascii=False) if isinstance(t, list) else (t or '[]')
        if 'change_note' in data:
            updates['change_note'] = (data['change_note'] or '').strip() or '编辑保存'
        if 'title' in updates and not updates.get('title', '').strip():
            return error_response("标题不能为空", 400)
        change_note = updates.pop('change_note', None)
        if change_note:
            updates['change_note'] = change_note
        @with_content_dao
        def _update(dao):
            return dao.update_item(item_id, user_id, **updates)
        item = _update()
        if not item:
            return error_response("内容不存在或无权修改", 404)
        return success_response(item, "更新成功")
    except Exception as e:
        return error_response(f"更新失败: {str(e)}", 500)

@api_bp.route('/content/<int:item_id>', methods=['DELETE'])
def delete_content_item(item_id):
    """删除内容项"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    try:
        @with_content_dao
        def _delete(dao):
            return dao.delete_item(item_id, user_id)
        ok = _delete()
        if not ok:
            return error_response("内容不存在或无权删除", 404)
        return success_response(message="删除成功")
    except Exception as e:
        return error_response(f"删除失败: {str(e)}", 500)

@api_bp.route('/content/<int:item_id>/versions', methods=['GET'])
def list_content_versions(item_id):
    """获取内容项的版本列表"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    try:
        @with_content_dao
        def _get_versions(dao):
            item = dao.get_item_by_id(item_id)
            if not item or item.get('user_id') != user_id:
                return None
            return dao.get_versions_by_item(item_id)
        versions = _get_versions()
        if versions is None:
            return error_response("内容不存在或无权访问", 404)
        return success_response(versions)
    except Exception as e:
        return error_response(f"获取版本列表失败: {str(e)}", 500)

@api_bp.route('/content/<int:item_id>/versions/<int:version_id>', methods=['GET'])
def get_content_version(item_id, version_id):
    """获取单个版本详情"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    try:
        @with_content_dao
        def _get(dao):
            item = dao.get_item_by_id(item_id)
            if not item or item.get('user_id') != user_id:
                return None
            ver = dao.get_version_by_id(version_id)
            if not ver or ver.get('content_item_id') != item_id:
                return None
            return ver
        ver = _get()
        if not ver:
            return error_response("版本不存在或无权访问", 404)
        return success_response(ver)
    except Exception as e:
        return error_response(f"获取版本失败: {str(e)}", 500)

@api_bp.route('/content/<int:item_id>/rollback', methods=['POST'])
def rollback_content(item_id):
    """回溯到指定版本"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    try:
        data = request.get_json() or {}
        version_id = data.get('version_id')
        if not version_id:
            return error_response("请指定 version_id", 400)
        @with_content_dao
        def _rollback(dao):
            return dao.rollback_to_version(item_id, user_id, version_id)
        item = _rollback()
        if not item:
            return error_response("回溯失败，内容或版本不存在", 404)
        return success_response(item, "回溯成功")
    except Exception as e:
        return error_response(f"回溯失败: {str(e)}", 500)

# ========== 文档导入导出 API ==========
@api_bp.route('/content/import', methods=['POST'])
def import_content_file():
    """导入文档到内容库（TXT/MD/DOCX）"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    file = request.files.get('file')
    if not file or not file.filename:
        return error_response("请选择要导入的文件", 400)
    try:
        from document_utils import parse_import_content
        content, err = parse_import_content(file.filename, file.read())
        if err:
            return error_response(err, 400)
        title = (request.form.get('title') or '').strip() or (file.filename.rsplit('.', 1)[0] or '导入文档')
        scene = (request.form.get('scene') or '').strip()
        theme = (request.form.get('theme') or '').strip()
        @with_content_dao
        def _create(dao):
            return dao.create_item(user_id, title[:80], content, scene, theme, 'draft')
        item = _create()
        return success_response(item, "导入成功")
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error_response(f"导入失败: {str(e)}", 500)

@api_bp.route('/content/<int:item_id>/export')
def export_content_item(item_id):
    """导出内容项为文件（TXT/MD/DOCX）"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    fmt = (request.args.get('format') or 'txt').lower()
    if fmt not in ('txt', 'md', 'docx'):
        return error_response("格式需为 txt、md 或 docx", 400)
    try:
        @with_content_dao
        def _get(dao):
            item = dao.get_item_by_id(item_id)
            if not item or item.get('user_id') != user_id:
                return None
            return item
        item = _get()
        if not item:
            return error_response("内容不存在或无权访问", 404)
        from document_utils import export_to_bytes, get_content_for_export
        content = get_content_for_export(item, 'content')
        title = item.get('title', '') or '未命名'
        filename = f"{title[:50]}.{fmt}"
        data, mime, err = export_to_bytes(content, filename, title)
        if err:
            return error_response(err, 400)
        from urllib.parse import quote
        safe_name = quote(filename)
        return Response(data, mimetype=mime, headers={
            'Content-Disposition': f'attachment; filename="{filename}"; filename*=UTF-8\'\'{safe_name}'
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error_response(f"导出失败: {str(e)}", 500)

@api_bp.route('/projects/<int:project_id>/export')
def export_project(project_id):
    """导出写作项目为文件（TXT/MD/DOCX）"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    fmt = (request.args.get('format') or 'txt').lower()
    if fmt not in ('txt', 'md', 'docx'):
        return error_response("格式需为 txt、md 或 docx", 400)
    try:
        @with_project_dao
        def _get(dao):
            proj = dao.get_project_by_id(project_id)
            if not proj or proj.get('user_id') != user_id:
                return None
            return proj
        project = _get()
        if not project:
            return error_response("项目不存在或无权访问", 404)
        from document_utils import export_to_bytes, get_content_for_export
        content = get_content_for_export(project, 'project')
        title = project.get('title', '') or project.get('topic', '') or '未命名'
        filename = f"{title[:50]}.{fmt}"
        data, mime, err = export_to_bytes(content, filename, title)
        if err:
            return error_response(err, 400)
        from urllib.parse import quote
        safe_name = quote(filename)
        return Response(data, mimetype=mime, headers={
            'Content-Disposition': f'attachment; filename="{filename}"; filename*=UTF-8\'\'{safe_name}'
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error_response(f"导出失败: {str(e)}", 500)

@api_bp.route('/projects/<int:project_id>/import', methods=['POST'])
def import_project_file(project_id):
    """导入文档到写作项目，返回提取的文本供前端填入当前阶段"""
    if 'user_id' not in session:
        return error_response("请先登录", 401)
    user_id = session.get('user_id')
    file = request.files.get('file')
    if not file or not file.filename:
        return error_response("请选择要导入的文件", 400)
    try:
        @with_project_dao
        def _get(dao):
            proj = dao.get_project_by_id(project_id)
            if not proj or proj.get('user_id') != user_id:
                return None
            return proj
        project = _get()
        if not project:
            return error_response("项目不存在或无权访问", 404)
        from document_utils import parse_import_content
        content, err = parse_import_content(file.filename, file.read())
        if err:
            return error_response(err, 400)
        return success_response({'content': content})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return error_response(f"导入失败: {str(e)}", 500)