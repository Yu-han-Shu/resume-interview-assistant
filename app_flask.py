# app_flask.py - 使用 Flask 搭建智能简历/面试助手

import os
import json
from flask import Flask, render_template, request, jsonify, session
from werkzeug.utils import secure_filename
from resume_parser import parse_resume_file
from llm_service import call_llm
from prompts import (
    PARSE_RESUME_PROMPT,
    MATCH_ANALYSIS_PROMPT,
    OPTIMIZATION_PROMPT,
    INTERVIEW_QUESTIONS_PROMPT,
    EVALUATE_ANSWER_PROMPT,
    REPORT_PROMPT
)

app = Flask(__name__)
app.secret_key = os.urandom(24)

# 配置上传文件夹
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/parse_resume', methods=['POST'])
def parse_resume():
    """解析简历"""
    if 'resume_file' not in request.files:
        return jsonify({'error': '请先上传简历文件'}), 400

    file = request.files['resume_file']
    if file.filename == '':
        return jsonify({'error': '未选择文件'}), 400

    if not allowed_file(file.filename):
        return jsonify({'error': '不支持的文件格式，请上传 PDF 或 Word 文件'}), 400

    try:
        # 保存文件
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)

        # 解析简历文本
        resume_text = parse_resume_file(file_path)

        # 调用大模型提取结构化信息
        prompt = PARSE_RESUME_PROMPT.format(resume_text=resume_text)
        structured_info = call_llm(prompt)

        # 保存到 session
        session['resume_text'] = resume_text
        session['structured_info'] = structured_info
        session['interview_records'] = []

        return jsonify({
            'success': True,
            'resume_text': resume_text,
            'structured_info': structured_info
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/analyze_match', methods=['POST'])
def analyze_match():
    """岗位匹配分析"""
    data = request.get_json()
    job_description = data.get('job_description', '')

    resume_info = session.get('structured_info', '')
    if not resume_info:
        return jsonify({'error': '请先上传并解析简历'}), 400

    if not job_description.strip():
        return jsonify({'error': '请输入目标岗位描述'}), 400

    try:
        # 匹配度分析
        match_prompt = MATCH_ANALYSIS_PROMPT.format(
            resume_info=resume_info,
            job_description=job_description
        )
        match_result = call_llm(match_prompt)

        # 优化建议
        optimization_prompt = OPTIMIZATION_PROMPT.format(
            resume_info=resume_info,
            job_description=job_description,
            match_analysis=match_result
        )
        optimization_result = call_llm(optimization_prompt)

        session['job_description'] = job_description

        return jsonify({
            'success': True,
            'match_result': match_result,
            'optimization_result': optimization_result
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/generate_questions', methods=['POST'])
def generate_questions():
    """生成面试问题"""
    resume_info = session.get('structured_info', '')
    job_description = session.get('job_description', '')

    if not resume_info:
        return jsonify({'error': '请先上传并解析简历'}), 400

    if not job_description:
        return jsonify({'error': '请先输入目标岗位描述'}), 400

    try:
        prompt = INTERVIEW_QUESTIONS_PROMPT.format(
            resume_info=resume_info,
            job_description=job_description
        )
        questions_text = call_llm(prompt)

        # 解析问题列表
        questions = []
        for line in questions_text.split('\n'):
            line = line.strip()
            if line and (line[0].isdigit() or line.startswith('-')):
                question = line.lstrip('0123456789.-、）) ')
                if question:
                    questions.append(question)

        if not questions:
            questions = [q.strip() for q in questions_text.split('\n') if q.strip()]

        session['questions'] = questions
        session['current_question_idx'] = 0
        session['interview_records'] = []

        return jsonify({
            'success': True,
            'questions_text': questions_text,
            'questions': questions
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/evaluate_answer', methods=['POST'])
def evaluate_answer():
    """点评回答"""
    data = request.get_json()
    question = data.get('question', '')
    answer = data.get('answer', '')

    if not question or not answer.strip():
        return jsonify({'error': '请输入你的回答'}), 400

    resume_info = session.get('structured_info', '')
    job_description = session.get('job_description', '')

    try:
        prompt = EVALUATE_ANSWER_PROMPT.format(
            question=question,
            answer=answer,
            resume_info=resume_info,
            job_description=job_description
        )
        feedback = call_llm(prompt)

        # 保存面试记录
        records = session.get('interview_records', [])
        records.append({
            'question': question,
            'answer': answer,
            'feedback': feedback
        })
        session['interview_records'] = records

        return jsonify({
            'success': True,
            'feedback': feedback
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/generate_report', methods=['POST'])
def generate_report():
    """生成面试评估报告"""
    job_description = session.get('job_description', '')
    records = session.get('interview_records', [])

    if not records:
        return jsonify({'error': '请先完成至少一道面试题的回答和点评'}), 400

    try:
        # 格式化面试记录
        records_text = ""
        for i, record in enumerate(records, 1):
            records_text += f"## 第{i}题\n"
            records_text += f"问题：{record['question']}\n"
            records_text += f"回答：{record['answer']}\n"
            records_text += f"点评：{record['feedback']}\n\n"

        prompt = REPORT_PROMPT.format(
            job_description=job_description,
            interview_records=records_text
        )
        report = call_llm(prompt)

        return jsonify({
            'success': True,
            'report': report
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)
