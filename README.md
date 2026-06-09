# 🎯 智能简历/面试助手

基于大语言模型（DeepSeek API）的智能求职辅助系统，帮助用户优化简历、准备面试。

## 📋 功能概述

| 功能 | 说明 |
|------|------|
| 📄 简历解析 | 支持 PDF/Word 格式上传，自动提取文本并结构化分析 |
| 🎯 岗位匹配 | 输入目标岗位，分析匹配度（0-100分），输出优势与不足 |
| ✏️ 简历优化 | 根据岗位要求，生成具体可执行的简历修改建议 |
| 🎤 模拟面试 | 结合简历和岗位生成 3-5 个个性化面试问题 |
| 💬 回答点评 | 对用户回答进行评价，指出优点、不足并给出参考回答 |
| 📋 评估报告 | 汇总面试过程，生成完整的面试表现评估报告 |

## 🏗️ 技术栈

- **前端界面**：Gradio
- **后端语言**：Python
- **大模型 API**：DeepSeek
- **PDF 解析**：PyPDF2
- **Word 解析**：python-docx

## 📁 项目结构

```
project/
├── app.py              # Gradio 主界面 + 交互逻辑
├── resume_parser.py    # 简历文件解析模块
├── llm_service.py      # DeepSeek API 调用封装
├── prompts.py          # Prompt 模板
├── .env                # API Key 配置
├── requirements.txt    # 依赖列表
└── README.md           # 项目说明
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

编辑 `.env` 文件，填入你的 DeepSeek API Key：

```
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxx
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-pro
```

> 💡 API Key 可在 [DeepSeek 开放平台](https://platform.deepseek.com/) 获取

### 3. 启动项目

```bash
python app.py
```

### 4. 访问系统

浏览器打开 http://localhost:8080

## 📖 使用流程

```
上传简历 (PDF/Word)
       ↓
系统解析并提取结构化信息
       ↓
输入目标岗位描述
       ↓
查看匹配度评分 + 优化建议
       ↓
进入模拟面试
       ↓
逐题回答 → 获得点评
       ↓
生成面试评估报告
```

### 界面说明

系统分为三个标签页：

1. **📄 简历上传与解析** - 上传简历文件，查看解析结果
2. **🎯 岗位匹配与优化** - 输入岗位描述，查看匹配分析和优化建议
3. **🎤 模拟面试** - 生成面试问题，回答并获得点评，最终生成报告

## 🔧 模块说明

### resume_parser.py - 简历解析

- `extract_text_from_pdf()` - PDF 文本提取
- `extract_text_from_docx()` - Word 文本提取
- `clean_resume_text()` - 文本清洗
- `parse_resume_file()` - 统一解析入口

### llm_service.py - 大模型调用

- `call_llm()` - 统一 API 调用函数，支持自定义 system prompt

### prompts.py - Prompt 模板

包含 6 个核心 Prompt：
- 简历信息结构化提取
- 岗位匹配度分析
- 简历优化建议生成
- 面试问题生成
- 回答点评
- 面试评估报告生成

## ⚠️ 注意事项

1. **API Key 安全**：请勿将 `.env` 文件提交到 Git 仓库
2. **文件格式**：仅支持 PDF 和 Word（.docx）格式
3. **PDF 要求**：请确保 PDF 为可复制文字版本，非图片扫描版
4. **网络环境**：需要能访问 DeepSeek API 服务器

## 📄 License

本项目为课程设计项目，仅供学习参考。
