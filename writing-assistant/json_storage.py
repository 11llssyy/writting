"""\nJSON文件存储模块\n替代数据库存储，使用JSON文件保存数据\n"""
import json
import os
from datetime import datetime
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict
from pathlib import Path

# 数据存储目录
DATA_DIR = Path('data')
USERS_FILE = DATA_DIR / 'users.json'
PROJECTS_FILE = DATA_DIR / 'projects.json'
CONTENT_ITEMS_FILE = DATA_DIR / 'content_items.json'
CONTENT_VERSIONS_FILE = DATA_DIR / 'content_versions.json'
CONFIG_FILE = DATA_DIR / 'config.json'
WRITING_GOALS_FILE = DATA_DIR / 'writing_goals.json'
WRITING_DAILY_STATS_FILE = DATA_DIR / 'writing_daily_stats.json'
WRITING_TEMPLATES_FILE = DATA_DIR / 'writing_templates.json'
USER_TEMPLATES_FILE = DATA_DIR / 'user_templates.json'

# 确保数据目录存在
DATA_DIR.mkdir(exist_ok=True)

@dataclass
class User:
    """用户数据类"""
    id: int
    username: str
    password_hash: str
    grade: str = '初中'
    subject: str = '语文'
    ai_provider: str = ''
    ai_model: str = ''
    ai_api_key: str = ''
    ai_base_url: str = ''
    created_at: str = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self):
        return asdict(self)

@dataclass
class WritingProject:
    """写作项目数据类"""
    id: int
    user_id: int
    title: str
    topic: str
    article_type: str
    subject: str
    grade: str = '初中'  # 添加年级字段
    template_id: Optional[int] = None  # 写作模板ID，关联写作模板库
    brainstorm_content: str = ''
    outline_content: str = ''
    writing_content: str = ''
    ai_feedback: str = ''
    final_score: int = 0
    scores: str = ''
    status: str = 'draft'
    word_count: int = 0
    created_at: str = None
    updated_at: str = None
    completed_at: str = None
    
    def __post_init__(self):
        now = datetime.now().isoformat()
        if self.created_at is None:
            self.created_at = now
        if self.updated_at is None:
            self.updated_at = now
    
    def to_dict(self):
        return asdict(self)

@dataclass
class ContentItem:
    """内容库数据类 - 个人内容库，支持场景/主题/状态分类"""
    id: int
    user_id: int
    title: str
    content: str = ''
    scene: str = ''       # 场景（用户自定义）
    theme: str = ''       # 主题（用户自定义）
    status: str = 'draft' # 状态：draft/archived/published
    tags: str = '[]'      # 标签 JSON 数组，如 ["素材","议论文"]
    source_project_id: int = None  # 来源写作项目ID，空表示独立创建
    created_at: str = None
    updated_at: str = None
    
    def __post_init__(self):
        now = datetime.now().isoformat()
        if self.created_at is None:
            self.created_at = now
        if self.updated_at is None:
            self.updated_at = now
    
    def to_dict(self):
        return asdict(self)

@dataclass
class ContentVersion:
    """内容版本数据类 - 记录每次编辑的快照"""
    id: int
    content_item_id: int
    version_number: int
    title: str = ''
    content: str = ''
    change_note: str = ''
    created_at: str = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self):
        return asdict(self)

class JSONStorage:
    """JSON文件存储管理器"""
    
    @staticmethod
    def _load_json(file_path: Path, default=None):
        """加载JSON文件"""
        if default is None:
            default = []
        
        if not file_path.exists():
            return default
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return default
    
    @staticmethod
    def _save_json(file_path: Path, data):
        """保存JSON文件"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except IOError:
            return False
    
    @staticmethod
    def _get_next_id(items: List[Dict]) -> int:
        """获取下一个ID"""
        if not items:
            return 1
        return max(item.get('id', 0) for item in items) + 1

class UserStorage(JSONStorage):
    """用户存储管理"""
    
    @classmethod
    def get_all_users(cls) -> List[Dict]:
        """获取所有用户"""
        return cls._load_json(USERS_FILE)
    
    @classmethod
    def get_user_by_id(cls, user_id: int) -> Optional[Dict]:
        """根据ID获取用户"""
        users = cls.get_all_users()
        for user in users:
            if user.get('id') == user_id:
                return user
        return None
    
    @classmethod
    def get_user_by_username(cls, username: str) -> Optional[Dict]:
        """根据用户名获取用户"""
        users = cls.get_all_users()
        for user in users:
            if user.get('username') == username:
                return user
        return None
    
    @classmethod
    def create_user(cls, username: str, password_hash: str, grade: str = '初中', subject: str = '语文') -> Dict:
        """创建用户"""
        users = cls.get_all_users()
        
        # 检查用户名是否已存在
        if cls.get_user_by_username(username):
            raise ValueError(f"用户名 '{username}' 已存在")
        
        user_id = cls._get_next_id(users)
        user = User(
            id=user_id,
            username=username,
            password_hash=password_hash,
            grade=grade,
            subject=subject
        )
        
        users.append(user.to_dict())
        cls._save_json(USERS_FILE, users)
        return user.to_dict()
    
    @classmethod
    def update_user(cls, user_id: int, **kwargs) -> Optional[Dict]:
        """更新用户信息"""
        users = cls.get_all_users()
        
        for i, user in enumerate(users):
            if user.get('id') == user_id:
                # 更新所有提供的字段，不检查是否已存在
                for key, value in kwargs.items():
                    user[key] = value
                # 添加更新时间
                user['updated_at'] = datetime.now().isoformat()
                cls._save_json(USERS_FILE, users)
                return user
        return None
    
    @classmethod
    def delete_user(cls, user_id: int) -> bool:
        """删除用户"""
        users = cls.get_all_users()
        
        for i, user in enumerate(users):
            if user.get('id') == user_id:
                users.pop(i)
                cls._save_json(USERS_FILE, users)
                return True
        return False

class ProjectStorage(JSONStorage):
    """项目存储管理"""
    
    @classmethod
    def get_all_projects(cls) -> List[Dict]:
        """获取所有项目"""
        return cls._load_json(PROJECTS_FILE)
    
    @classmethod
    def get_project_by_id(cls, project_id: int) -> Optional[Dict]:
        """根据ID获取项目"""
        projects = cls.get_all_projects()
        for project in projects:
            if project.get('id') == project_id:
                return project
        return None
    
    @classmethod
    def get_projects_by_user(cls, user_id: int, status: Optional[str] = None) -> List[Dict]:
        """获取用户的项目"""
        projects = cls.get_all_projects()
        user_projects = [p for p in projects if p.get('user_id') == user_id]
        
        if status:
            user_projects = [p for p in user_projects if p.get('status') == status]
        
        # 按创建时间倒序排列
        user_projects.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        return user_projects
    
    @classmethod
    def create_project(cls, user_id: int, title: str, topic: str, article_type: str, subject: str, grade: str = '初中', template_id: Optional[int] = None) -> Dict:
        """创建项目"""
        projects = cls.get_all_projects()
        
        project_id = cls._get_next_id(projects)
        project = WritingProject(
            id=project_id,
            user_id=user_id,
            title=title,
            topic=topic,
            article_type=article_type,
            subject=subject,
            grade=grade,
            template_id=template_id
        )
        d = project.to_dict()
        projects.append(d)
        cls._save_json(PROJECTS_FILE, projects)
        return d
    
    # 允许在 update 时新增的字段（如 template_id）
    _EXTRA_KEYS = frozenset({'template_id'})
    
    @classmethod
    def update_project(cls, project_id: int, **kwargs) -> Optional[Dict]:
        """更新项目"""
        projects = cls.get_all_projects()
        
        for i, project in enumerate(projects):
            if project.get('id') == project_id:
                for key, value in kwargs.items():
                    if key in project or key in cls._EXTRA_KEYS:
                        project[key] = value
                project['updated_at'] = datetime.now().isoformat()
                cls._save_json(PROJECTS_FILE, projects)
                return project
        return None
    
    @classmethod
    def delete_project(cls, project_id: int) -> bool:
        """删除项目"""
        projects = cls.get_all_projects()
        
        for i, project in enumerate(projects):
            if project.get('id') == project_id:
                projects.pop(i)
                cls._save_json(PROJECTS_FILE, projects)
                return True
        return False
    
    @classmethod
    def get_recent_projects(cls, limit: int = 10) -> List[Dict]:
        """获取最近的项目"""
        projects = cls.get_all_projects()
        projects.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        return projects[:limit]

class ContentStorage(JSONStorage):
    """内容库存储管理"""
    
    @classmethod
    def get_all_items(cls) -> List[Dict]:
        """获取所有内容项"""
        return cls._load_json(CONTENT_ITEMS_FILE)
    
    @classmethod
    def get_item_by_id(cls, item_id: int) -> Optional[Dict]:
        """根据ID获取内容项"""
        items = cls.get_all_items()
        for item in items:
            if item.get('id') == item_id:
                return item
        return None
    
    @classmethod
    def get_items_by_user(cls, user_id: int, scene: str = None, theme: str = None, 
                         status: str = None, keyword: str = None, tags: List[str] = None) -> List[Dict]:
        """获取用户的内容项，支持按场景/主题/状态/关键词/标签筛选"""
        items = cls.get_all_items()
        user_items = [i for i in items if i.get('user_id') == user_id]
        
        if scene:
            user_items = [i for i in user_items if (i.get('scene') or '').strip() == scene.strip()]
        if theme:
            user_items = [i for i in user_items if (i.get('theme') or '').strip() == theme.strip()]
        if status:
            user_items = [i for i in user_items if (i.get('status') or 'draft') == status]
        if keyword:
            kw = keyword.strip().lower()
            if kw:
                user_items = [i for i in user_items 
                    if kw in (i.get('title') or '').lower() or kw in (i.get('content') or '').lower()]
        if tags:
            tag_set = set(t.strip().lower() for t in tags if t and t.strip())
            if tag_set:
                def has_any_tag(item):
                    try:
                        tlist = json.loads(item.get('tags') or '[]')
                        return tag_set & set((t or '').lower() for t in tlist if t)
                    except (json.JSONDecodeError, TypeError):
                        return False
                user_items = [i for i in user_items if has_any_tag(i)]
        
        user_items.sort(key=lambda x: x.get('updated_at', x.get('created_at', '')), reverse=True)
        return user_items
    
    @classmethod
    def get_item_by_project(cls, user_id: int, project_id: int) -> Optional[Dict]:
        """根据写作项目ID获取关联的内容项"""
        items = cls.get_all_items()
        for item in items:
            if item.get('user_id') == user_id and item.get('source_project_id') == project_id:
                return item
        return None
    
    @classmethod
    def get_user_categories(cls, user_id: int) -> Dict[str, List[str]]:
        """获取用户已使用的场景、主题、标签列表（用于筛选下拉）"""
        items = cls.get_items_by_user(user_id)
        scenes = sorted(set((i.get('scene') or '').strip() for i in items if (i.get('scene') or '').strip()))
        themes = sorted(set((i.get('theme') or '').strip() for i in items if (i.get('theme') or '').strip()))
        all_tags = set()
        for i in items:
            try:
                tlist = json.loads(i.get('tags') or '[]')
                all_tags.update((t or '').strip() for t in tlist if t and (t or '').strip())
            except (json.JSONDecodeError, TypeError):
                pass
        return {'scenes': scenes, 'themes': themes, 'tags': sorted(all_tags)}
    
    @classmethod
    def create_item(cls, user_id: int, title: str, content: str = '', scene: str = '', 
                    theme: str = '', status: str = 'draft', tags: str = '[]',
                    source_project_id: int = None) -> Dict:
        """创建内容项"""
        items = cls.get_all_items()
        item_id = cls._get_next_id(items)
        item = ContentItem(
            id=item_id,
            user_id=user_id,
            title=title,
            content=content,
            scene=scene or '',
            theme=theme or '',
            status=status or 'draft',
            tags=tags if isinstance(tags, str) else json.dumps(tags or [], ensure_ascii=False),
            source_project_id=source_project_id
        )
        items.append(item.to_dict())
        cls._save_json(CONTENT_ITEMS_FILE, items)
        return item.to_dict()
    
    @classmethod
    def update_item(cls, item_id: int, user_id: int, **kwargs) -> Optional[Dict]:
        """更新内容项，内容或标题变化时自动创建版本记录"""
        change_note = kwargs.pop('change_note', '') or '编辑保存'
        items = cls.get_all_items()
        allowed_keys = {'title', 'content', 'scene', 'theme', 'status', 'tags'}
        for i, item in enumerate(items):
            if item.get('id') == item_id and item.get('user_id') == user_id:
                old_content = item.get('content', '')
                old_title = item.get('title', '')
                for key, value in kwargs.items():
                    if key in allowed_keys:
                        item[key] = value
                item['updated_at'] = datetime.now().isoformat()
                cls._save_json(CONTENT_ITEMS_FILE, items)
                # 内容或标题变化时创建版本；或用户填写了修改说明时也创建（便于记录备注）
                content_changed = kwargs.get('content', old_content) != old_content or kwargs.get('title', old_title) != old_title
                note_provided = change_note and change_note.strip() and change_note != '编辑保存'
                if content_changed or note_provided:
                    VersionStorage.create_version(
                        content_item_id=item_id,
                        title=item.get('title', ''),
                        content=item.get('content', ''),
                        change_note=change_note
                    )
                return item
        return None
    
    @classmethod
    def delete_item(cls, item_id: int, user_id: int) -> bool:
        """删除内容项"""
        items = cls.get_all_items()
        for i, item in enumerate(items):
            if item.get('id') == item_id and item.get('user_id') == user_id:
                items.pop(i)
                cls._save_json(CONTENT_ITEMS_FILE, items)
                return True
        return False

class VersionStorage(JSONStorage):
    """内容版本存储管理"""
    
    @classmethod
    def get_all_versions(cls) -> List[Dict]:
        return cls._load_json(CONTENT_VERSIONS_FILE)
    
    @classmethod
    def get_versions_by_item(cls, content_item_id: int) -> List[Dict]:
        """获取某内容项的所有版本，按版本号倒序"""
        versions = cls.get_all_versions()
        item_versions = [v for v in versions if v.get('content_item_id') == content_item_id]
        item_versions.sort(key=lambda x: x.get('version_number', 0), reverse=True)
        return item_versions
    
    @classmethod
    def get_version_by_id(cls, version_id: int) -> Optional[Dict]:
        versions = cls.get_all_versions()
        for v in versions:
            if v.get('id') == version_id:
                return v
        return None
    
    @classmethod
    def create_version(cls, content_item_id: int, title: str, content: str, change_note: str = '') -> Dict:
        """创建新版本"""
        versions = cls.get_all_versions()
        item_versions = [v for v in versions if v.get('content_item_id') == content_item_id]
        next_num = max((v.get('version_number', 0) for v in item_versions), default=0) + 1
        version_id = cls._get_next_id(versions)
        ver = ContentVersion(
            id=version_id,
            content_item_id=content_item_id,
            version_number=next_num,
            title=title,
            content=content,
            change_note=change_note or '编辑保存'
        )
        versions.append(ver.to_dict())
        cls._save_json(CONTENT_VERSIONS_FILE, versions)
        return ver.to_dict()

class ConfigStorage(JSONStorage):
    """配置存储管理"""
    
    @classmethod
    def get_all_configs(cls) -> Dict[str, Any]:
        """获取所有配置"""
        return cls._load_json(CONFIG_FILE, {})
    
    @classmethod
    def get_config(cls, key: str, default=None):
        """获取配置值"""
        configs = cls.get_all_configs()
        return configs.get(key, default)
    
    @classmethod
    def set_config(cls, key: str, value: Any, description: str = '') -> bool:
        """设置配置值"""
        configs = cls.get_all_configs()
        configs[key] = {
            'value': value,
            'description': description,
            'updated_at': datetime.now().isoformat()
        }
        return cls._save_json(CONFIG_FILE, configs)
    
    @classmethod
    def delete_config(cls, key: str) -> bool:
        """删除配置"""
        configs = cls.get_all_configs()
        if key in configs:
            del configs[key]
            cls._save_json(CONFIG_FILE, configs)
            return True
        return False

class WritingGoalsStorage(JSONStorage):
    """写作目标存储 - 每日/每周字数目标"""
    
    @classmethod
    def get_goals(cls) -> List[Dict]:
        return cls._load_json(WRITING_GOALS_FILE, [])
    
    @classmethod
    def get_goals_by_user(cls, user_id: int) -> Optional[Dict]:
        goals = cls.get_goals()
        for g in goals:
            if g.get('user_id') == user_id:
                return g
        return None
    
    @classmethod
    def set_goals(cls, user_id: int, daily_goal: int = 0, weekly_goal: int = 0) -> Dict:
        goals = cls.get_goals()
        for g in goals:
            if g.get('user_id') == user_id:
                g['daily_goal'] = max(0, daily_goal)
                g['weekly_goal'] = max(0, weekly_goal)
                g['updated_at'] = datetime.now().isoformat()
                cls._save_json(WRITING_GOALS_FILE, goals)
                return g
        g = {
            'id': cls._get_next_id(goals),
            'user_id': user_id,
            'daily_goal': max(0, daily_goal),
            'weekly_goal': max(0, weekly_goal),
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }
        goals.append(g)
        cls._save_json(WRITING_GOALS_FILE, goals)
        return g

class WritingDailyStatsStorage(JSONStorage):
    """写作日统计存储 - 按日记录字数变化"""
    
    @classmethod
    def get_all_stats(cls) -> List[Dict]:
        return cls._load_json(WRITING_DAILY_STATS_FILE, [])
    
    @classmethod
    def add_words(cls, user_id: int, date_str: str, words_delta: int) -> None:
        """记录某日字数变化（可正可负）"""
        if words_delta == 0:
            return
        stats = cls.get_all_stats()
        today = date_str if date_str else datetime.now().strftime('%Y-%m-%d')
        found = False
        for s in stats:
            if s.get('user_id') == user_id and s.get('date') == today:
                s['word_count'] = s.get('word_count', 0) + words_delta
                s['updated_at'] = datetime.now().isoformat()
                found = True
                break
        if not found:
            stats.append({
                'id': cls._get_next_id(stats),
                'user_id': user_id,
                'date': today,
                'word_count': words_delta,
                'created_at': datetime.now().isoformat(),
                'updated_at': datetime.now().isoformat()
            })
        cls._save_json(WRITING_DAILY_STATS_FILE, stats)
    
    @classmethod
    def get_stats_by_user(cls, user_id: int, days: int = 30) -> List[Dict]:
        """获取用户最近 N 天的每日统计"""
        from datetime import timedelta
        stats = cls.get_all_stats()
        user_stats = [s for s in stats if s.get('user_id') == user_id]
        user_stats.sort(key=lambda x: x.get('date', ''), reverse=True)
        return user_stats[:days]

# 系统模板 ID 范围 1-999，用户模板从 1000 起
USER_TEMPLATE_ID_START = 1000

def _structure_skeleton(sections: List[str]) -> str:
    """根据分段标题列表生成正文结构骨架"""
    if not sections:
        return ''
    return '\n\n'.join(f'【{s}】\n\n' for s in sections)

def _default_system_templates() -> List[Dict]:
    """预设系统写作模板"""
    return [
        {
            'id': 1,
            'name': '议论文',
            'category': '议论文',
            'is_system': True,
            'brainstorm_hint': '💡 议论文构思要点：\n• 明确中心论点和分论点\n• 准备论据（事实、道理、数据）\n• 思考论证方法（举例、对比、引用等）\n• 考虑论点间的逻辑关系\n• 预判可能的反面观点',
            'outline_hint': '📝 议论文提纲要点：\n• 开门见山，提出中心论点\n• 分论点一 + 论据 + 论证\n• 分论点二 + 论据 + 论证\n• 分论点三（可选）+ 论据 + 论证\n• 总结全文，升华主旨',
            'writing_hint': '✍️ 议论文写作提示：\n• 论点明确、论据充分、论证严密\n• 注意段落间的过渡与照应\n• 语言准确、逻辑清晰',
            'structure_sections': ['引言', '分论点一', '分论点二', '分论点三', '结论'],
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        },
        {
            'id': 2,
            'name': '记叙文',
            'category': '记叙文',
            'is_system': True,
            'brainstorm_hint': '💡 记叙文构思要点：\n• 确定叙事线索（时间、空间、情感）\n• 提炼人物与事件要点\n• 思考高潮与转折设置\n• 明确记叙顺序（顺叙/倒叙/插叙）\n• 考虑细节与情感表达',
            'outline_hint': '📝 记叙文提纲要点：\n• 开篇：引入场景或人物\n• 起因：交代背景、动机\n• 经过：事件发展、冲突与转折\n• 高潮：最紧张或最动人处\n• 结局：收束与感悟',
            'writing_hint': '✍️ 记叙文写作提示：\n• 六要素完整（时、地、人、事、因、果）\n• 详略得当，重点突出\n• 适当运用描写与抒情',
            'structure_sections': ['开头', '起因', '经过', '高潮', '结局'],
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        },
        {
            'id': 3,
            'name': '说明文',
            'category': '说明文',
            'is_system': True,
            'brainstorm_hint': '💡 说明文构思要点：\n• 明确说明对象与目的\n• 收集准确的事实与数据\n• 确定说明顺序（空间/时间/逻辑）\n• 选择说明方法（举例子、列数字、作比较等）\n• 考虑读者理解难度',
            'outline_hint': '📝 说明文提纲要点：\n• 引出说明对象\n• 特征/成因/过程等（分点说明）\n• 各部分之间的逻辑关系\n• 总结要点或展望',
            'writing_hint': '✍️ 说明文写作提示：\n• 语言准确、客观、简洁\n• 条理清晰，层次分明\n• 适当运用说明方法',
            'structure_sections': ['引言', '特征说明一', '特征说明二', '总结'],
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        },
        {
            'id': 4,
            'name': '应用文',
            'category': '应用文',
            'is_system': True,
            'brainstorm_hint': '💡 应用文构思要点：\n• 明确文体（书信、通知、倡议书等）\n• 确定格式要求（称呼、落款等）\n• 提炼核心信息与目的\n• 考虑受众与场合',
            'outline_hint': '📝 应用文提纲要点：\n• 标题（若有）\n• 称呼/开场白\n• 正文：主要事项分点叙述\n• 结尾：期望/号召/感谢等\n• 落款与日期',
            'writing_hint': '✍️ 应用文写作提示：\n• 格式规范，要素齐全\n• 语言得体，简明扼要\n• 内容真实，目的明确',
            'structure_sections': ['称呼/开场', '正文', '结尾', '落款'],
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }
    ]

_STRUCTURE_FALLBACK = {
    '议论文': ['引言', '分论点一', '分论点二', '分论点三', '结论'],
    '记叙文': ['开头', '起因', '经过', '高潮', '结局'],
    '说明文': ['引言', '特征说明一', '特征说明二', '总结'],
    '应用文': ['称呼/开场', '正文', '结尾', '落款'],
}

class WritingTemplateStorage(JSONStorage):
    """写作模板存储 - 系统预设模板"""
    
    @classmethod
    def get_all_system(cls) -> List[Dict]:
        """获取所有系统模板，若文件不存在则初始化；旧模板补全 structure_sections"""
        data = cls._load_json(WRITING_TEMPLATES_FILE, None)
        if data is None or not data:
            data = _default_system_templates()
            cls._save_json(WRITING_TEMPLATES_FILE, data)
        else:
            changed = False
            for t in data:
                if 'structure_sections' not in t or not t.get('structure_sections'):
                    t['structure_sections'] = _STRUCTURE_FALLBACK.get(t.get('category', ''), [])
                    changed = True
            if changed:
                cls._save_json(WRITING_TEMPLATES_FILE, data)
        return data
    
    @classmethod
    def get_by_id(cls, template_id: int) -> Optional[Dict]:
        """根据 ID 获取模板，优先系统模板"""
        if template_id < USER_TEMPLATE_ID_START:
            templates = cls.get_all_system()
            for t in templates:
                if t.get('id') == template_id:
                    return t
            return None
        return UserTemplateStorage.get_by_id(template_id)

class UserTemplateStorage(JSONStorage):
    """用户自定义写作模板存储"""
    
    @classmethod
    def get_all(cls) -> List[Dict]:
        return cls._load_json(USER_TEMPLATES_FILE, [])
    
    @classmethod
    def get_by_id(cls, template_id: int) -> Optional[Dict]:
        templates = cls.get_all()
        for t in templates:
            if t.get('id') == template_id:
                return t
        return None
    
    @classmethod
    def get_by_user(cls, user_id: int) -> List[Dict]:
        """获取某用户的全部自定义模板"""
        templates = cls.get_all()
        return [t for t in templates if t.get('user_id') == user_id]
    
    @classmethod
    def get_available_for_user(cls, user_id: int) -> List[Dict]:
        """获取用户可用的全部模板（系统 + 用户自定义）"""
        system = WritingTemplateStorage.get_all_system()
        custom = cls.get_by_user(user_id)
        for t in custom:
            t['is_system'] = False
        for t in system:
            t['is_system'] = True
        return system + custom
    
    @classmethod
    def create(cls, user_id: int, name: str, category: str,
               brainstorm_hint: str, outline_hint: str, writing_hint: str,
               structure_sections: List[str] = None) -> Dict:
        """创建用户自定义模板"""
        templates = cls.get_all()
        next_id = USER_TEMPLATE_ID_START
        for t in templates:
            rid = t.get('id', 0)
            if rid >= USER_TEMPLATE_ID_START and rid >= next_id:
                next_id = rid + 1
        now = datetime.now().isoformat()
        sections = structure_sections if structure_sections else []
        item = {
            'id': next_id,
            'user_id': user_id,
            'name': name,
            'category': category,
            'is_system': False,
            'brainstorm_hint': brainstorm_hint,
            'outline_hint': outline_hint,
            'writing_hint': writing_hint,
            'structure_sections': sections,
            'created_at': now,
            'updated_at': now
        }
        templates.append(item)
        cls._save_json(USER_TEMPLATES_FILE, templates)
        return item
    
    @classmethod
    def update(cls, template_id: int, user_id: int, **kwargs) -> Optional[Dict]:
        """更新用户自定义模板"""
        allowed = ('name', 'category', 'brainstorm_hint', 'outline_hint', 'writing_hint', 'structure_sections')
        templates = cls.get_all()
        for t in templates:
            if t.get('id') == template_id and t.get('user_id') == user_id:
                for k, v in kwargs.items():
                    if k in allowed:
                        t[k] = v
                t['updated_at'] = datetime.now().isoformat()
                cls._save_json(USER_TEMPLATES_FILE, templates)
                return t
        return None
    
    @classmethod
    def delete(cls, template_id: int, user_id: int) -> bool:
        """删除用户自定义模板"""
        templates = cls.get_all()
        for i, t in enumerate(templates):
            if t.get('id') == template_id and t.get('user_id') == user_id:
                templates.pop(i)
                cls._save_json(USER_TEMPLATES_FILE, templates)
                return True
        return False

def init_writing_templates():
    """确保系统写作模板文件存在"""
    WritingTemplateStorage.get_all_system()

def init_default_data():
    """初始化默认数据"""
    # 创建默认用户
    try:
        from auth_utils import hash_password
        password_hash, _ = hash_password('default123')
        UserStorage.create_user(
            username='267278466@qq.com',
            password_hash=password_hash,
            grade='初中',
            subject='语文'
        )
        print("默认用户创建成功")
    except ValueError:
        print("默认用户已存在")
    
    # 创建默认配置
    default_configs = {
        'ai_model': 'gpt-3.5-turbo',
        'max_word_count': 800,
        'enable_ai_suggestions': True,
        'auto_save_interval': 30
    }
    
    for key, value in default_configs.items():
        if ConfigStorage.get_config(key) is None:
            ConfigStorage.set_config(key, value, f"默认配置: {key}")
    
    init_writing_templates()
    print("默认配置初始化完成")

if __name__ == '__main__':
    init_default_data()