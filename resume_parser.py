# resume_parser.py - 简历文件解析模块

import os
import re
from PyPDF2 import PdfReader
from docx import Document


def extract_text_from_pdf(file_path):
    """读取 PDF 文件内容"""
    try:
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text.strip()
    except Exception as e:
        raise Exception(f"PDF 文件解析失败：{str(e)}")


def extract_text_from_docx(file_path):
    """读取 Word 文件内容（支持段落+表格）"""
    try:
        doc = Document(file_path)
        text_parts = []

        # 1. 读取所有段落
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text.strip())

        # 2. 读取所有表格内容（简历常用表格排版）
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_text.append(cell_text)
                if row_text:
                    text_parts.append(" | ".join(row_text))

        # 3. 读取页眉页脚
        for section in doc.sections:
            header = section.header
            footer = section.footer
            for paragraph in header.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text.strip())
            for paragraph in footer.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text.strip())

        return "\n".join(text_parts)
    except Exception as e:
        raise Exception(f"Word 文件解析失败：{str(e)}")


def clean_resume_text(text):
    """清洗简历文本"""
    if not text:
        return ""

    # 去除多余空行
    text = re.sub(r'\n\s*\n', '\n', text)
    # 去除行首行尾空格
    lines = [line.strip() for line in text.split('\n')]
    # 过滤空行
    lines = [line for line in lines if line]
    # 合并文本
    text = '\n'.join(lines)
    # 去除控制字符，保留邮箱、链接、技术栈等常见符号。
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)

    return text


def parse_resume_file(file_path):
    """统一入口：判断文件格式并调用对应解析"""
    if not os.path.exists(file_path):
        raise Exception("文件不存在，请重新上传")

    # 获取文件扩展名
    ext = os.path.splitext(file_path)[1].lower()

    if ext == '.pdf':
        text = extract_text_from_pdf(file_path)
        if not text:
            raise Exception("PDF 文件内容为空，或为图片扫描版，系统无法直接提取文字")
    elif ext == '.docx':
        text = extract_text_from_docx(file_path)
        if not text:
            raise Exception("Word 文件内容为空")
    elif ext == '.doc':
        raise Exception("暂不支持旧版 .doc 文件，请另存为 .docx 或 PDF 后重新上传")
    else:
        raise Exception(f"不支持的文件格式：{ext}，当前仅支持 PDF 和 Word（.docx）格式")

    # 清洗文本
    cleaned_text = clean_resume_text(text)

    return cleaned_text
