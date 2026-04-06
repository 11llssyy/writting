"""
多格式文档导入与导出工具
支持 TXT、MD、DOCX 格式
"""
import io
from typing import Tuple, Optional

SUPPORTED_IMPORT = ['.txt', '.md', '.docx']
SUPPORTED_EXPORT = ['.txt', '.md', '.docx']


def parse_import_content(filename: str, file_bytes: bytes) -> Tuple[str, Optional[str]]:
    """
    解析上传文件，提取纯文本内容
    :param filename: 文件名（用于判断格式）
    :param file_bytes: 文件二进制内容
    :return: (提取的文本内容, 错误信息，成功时为 None)
    """
    ext = (filename or '').lower()
    if not any(ext.endswith(e) for e in SUPPORTED_IMPORT):
        return '', f'不支持的文件格式，请使用: {", ".join(SUPPORTED_IMPORT)}'

    try:
        if ext.endswith('.txt') or ext.endswith('.md'):
            return file_bytes.decode('utf-8', errors='replace'), None
        if ext.endswith('.docx'):
            return _parse_docx(file_bytes), None
    except Exception as e:
        return '', f'解析失败: {str(e)}'
    return '', '未知格式'


def _parse_docx(file_bytes: bytes) -> str:
    """解析 DOCX 文件"""
    from docx import Document
    doc = Document(io.BytesIO(file_bytes))
    parts = []
    for para in doc.paragraphs:
        if para.text.strip():
            parts.append(para.text)
    return '\n\n'.join(parts) if parts else ''


def export_to_bytes(content: str, filename: str, title: str = '') -> Tuple[bytes, str, Optional[str]]:
    """
    将内容导出为指定格式的字节流
    :param content: 正文内容
    :param filename: 目标文件名（含扩展名）
    :param title: 可选标题（用于 docx 等）
    :return: (文件字节, 建议的 MIME 类型, 错误信息)
    """
    ext = (filename or '').lower()
    if not any(ext.endswith(e) for e in SUPPORTED_EXPORT):
        return b'', '', f'不支持的导出格式，请使用: {", ".join(SUPPORTED_EXPORT)}'

    try:
        if ext.endswith('.txt'):
            return content.encode('utf-8'), 'text/plain; charset=utf-8', None
        if ext.endswith('.md'):
            md = f"# {title}\n\n{content}" if title else content
            return md.encode('utf-8'), 'text/markdown; charset=utf-8', None
        if ext.endswith('.docx'):
            buf = _create_docx(content, title)
            return buf.getvalue(), 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', None
    except Exception as e:
        return b'', '', f'导出失败: {str(e)}'
    return b'', '', '未知格式'


def _create_docx(content: str, title: str = '') -> io.BytesIO:
    """创建 DOCX 文档"""
    from docx import Document
    from docx.shared import Pt
    doc = Document()
    if title:
        doc.add_heading(title, 0)
    for para in (content or '').split('\n\n'):
        para = para.strip()
        if para:
            doc.add_paragraph(para)
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf


def get_content_for_export(item_or_project: dict, source: str = 'content') -> str:
    """
    从内容项或写作项目中提取用于导出的纯文本
    :param item_or_project: 内容项或项目字典
    :param source: 'content' 或 'project'
    """
    if source == 'project':
        parts = []
        if item_or_project.get('topic'):
            parts.append(f"题目：{item_or_project['topic']}")
        if item_or_project.get('brainstorm_content'):
            parts.append(f"\n【构思】\n{item_or_project['brainstorm_content']}")
        if item_or_project.get('outline_content'):
            parts.append(f"\n【提纲】\n{item_or_project['outline_content']}")
        if item_or_project.get('writing_content'):
            parts.append(f"\n【正文】\n{item_or_project['writing_content']}")
        return '\n'.join(parts) if parts else ''
    # content item
    raw = item_or_project.get('content', '')
    try:
        import json
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            p = []
            if parsed.get('brainstorm'):
                p.append(f"【构思】\n{parsed['brainstorm']}")
            if parsed.get('outline'):
                p.append(f"【提纲】\n{parsed['outline']}")
            if parsed.get('writing'):
                p.append(f"【正文】\n{parsed['writing']}")
            return '\n\n'.join(p) if p else raw
    except (json.JSONDecodeError, TypeError):
        pass
    return raw or ''


def extract_content_text_for_insert(item: dict) -> str:
    """
    从内容项提取纯文本，用于插入到写作阶段
    与 get_content_for_export 逻辑一致，供写作页调用
    """
    return get_content_for_export(item, 'content')
