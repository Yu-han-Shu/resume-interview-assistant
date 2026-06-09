# app.py - 智能简历/面试助手 Gradio 主界面

import os
import gradio as gr
from resume_parser import parse_resume_file
from llm_service import call_llm
from prompts import (
    PARSE_RESUME_PROMPT,
    MATCH_AND_OPTIMIZATION_PROMPT,
    INTERVIEW_QUESTIONS_PROMPT,
    EVALUATE_ANSWER_PROMPT,
    REPORT_PROMPT
)

LOCALHOST_NO_PROXY = {"localhost", "127.0.0.1", "::1"}


def ensure_localhost_no_proxy():
    """Keep Gradio's local startup check from being routed through proxies."""
    for env_name in ("NO_PROXY", "no_proxy"):
        existing = os.getenv(env_name, "")
        values = {item.strip() for item in existing.split(",") if item.strip()}
        missing = LOCALHOST_NO_PROXY - values
        if missing:
            values.update(missing)
            os.environ[env_name] = ",".join(sorted(values))


ensure_localhost_no_proxy()


# ==================== 核心功能函数 ====================

DEBUG = os.getenv("APP_DEBUG", "").lower() in {"1", "true", "yes"}


def debug_log(message):
    """Print debug logs only when APP_DEBUG is enabled."""
    if DEBUG:
        print(message)


def render_prompt(template, **values):
    """Render prompt placeholders without treating example JSON braces as fields."""
    open_token = "__PROMPT_LITERAL_OPEN_BRACE__"
    close_token = "__PROMPT_LITERAL_CLOSE_BRACE__"
    prompt = template.replace("{{", open_token).replace("}}", close_token)

    for key, value in values.items():
        prompt = prompt.replace("{" + key + "}", "" if value is None else str(value))

    return prompt.replace(open_token, "{").replace(close_token, "}")


def split_match_and_optimization(result):
    """Split combined LLM output into the two UI panels."""
    marker = "## 简历优化建议"
    if marker not in result:
        return result, ""

    match_result, optimization_result = result.split(marker, 1)
    return match_result.strip(), (marker + optimization_result).strip()


def upload_and_parse_resume(file):
    """上传并解析简历"""
    if file is None:
        return "请先上传简历文件", "", None, None

    try:
        # 获取文件路径
        file_path = file.name if hasattr(file, 'name') else file
        debug_log(f"[DEBUG] File path: {file_path}")

        # 解析简历文本
        resume_text = parse_resume_file(file_path)
        debug_log(f"[DEBUG] Resume text length: {len(resume_text)}")
        debug_log(f"[DEBUG] Resume text preview: {resume_text[:200]}")

        # 调用大模型提取结构化信息
        prompt = render_prompt(PARSE_RESUME_PROMPT, resume_text=resume_text)
        debug_log("[DEBUG] Calling LLM...")
        structured_info = call_llm(prompt)
        debug_log(f"[DEBUG] LLM response length: {len(structured_info)}")

        return resume_text, structured_info, structured_info, None
    except Exception as e:
        import traceback
        debug_log(f"[ERROR] {str(e)}")
        debug_log(f"[ERROR] Traceback: {traceback.format_exc()}")
        return f"解析失败：{str(e)}", "", None, None


def analyze_job_match(resume_info, job_description):
    """分析岗位匹配度"""
    if not resume_info or not resume_info.strip():
        gr.Warning("⚠️ 请先在「简历上传与解析」标签页上传并解析简历")
        return "请先上传并解析简历", ""

    if not job_description or not job_description.strip():
        gr.Warning("⚠️ 请输入目标岗位描述")
        return "请输入目标岗位描述", ""

    try:
        prompt = render_prompt(
            MATCH_AND_OPTIMIZATION_PROMPT,
            resume_info=resume_info,
            job_description=job_description
        )
        result = call_llm(prompt)
        return split_match_and_optimization(result)
    except Exception as e:
        gr.Warning(f"❌ 分析失败：{str(e)}")
        return f"分析失败：{str(e)}", ""


def generate_interview_questions(resume_info, job_description):
    """生成面试问题"""
    if not resume_info or not resume_info.strip():
        return "请先上传并解析简历", []

    if not job_description or not job_description.strip():
        return "请输入目标岗位描述", []

    try:
        prompt = render_prompt(
            INTERVIEW_QUESTIONS_PROMPT,
            resume_info=resume_info,
            job_description=job_description
        )
        questions_text = call_llm(prompt)

        # 简单解析问题列表
        questions = []
        for line in questions_text.split('\n'):
            line = line.strip()
            if line and (line[0].isdigit() or line.startswith('-')):
                # 去掉序号
                question = line.lstrip('0123456789.-、）) ')
                if question:
                    questions.append(question)

        if not questions:
            # 如果解析失败，按换行分割
            questions = [q.strip() for q in questions_text.split('\n') if q.strip()]

        return questions_text, questions
    except Exception as e:
        return f"生成失败：{str(e)}", []


def evaluate_single_answer(question, answer, resume_info, job_description):
    """点评单个回答"""
    if not question or not question.strip():
        return "请先生成面试问题"

    if not answer or not answer.strip():
        return "请输入你的回答"

    try:
        prompt = render_prompt(
            EVALUATE_ANSWER_PROMPT,
            question=question,
            answer=answer,
            resume_info=resume_info,
            job_description=job_description
        )
        feedback = call_llm(prompt)
        return feedback
    except Exception as e:
        return f"点评失败：{str(e)}"


def generate_final_report(job_description, interview_records_text):
    """生成最终面试评估报告"""
    if not interview_records_text or not interview_records_text.strip():
        return "请先完成至少一道面试题的回答和点评"

    try:
        prompt = render_prompt(
            REPORT_PROMPT,
            job_description=job_description,
            interview_records=interview_records_text
        )
        report = call_llm(prompt)
        return report
    except Exception as e:
        return f"报告生成失败：{str(e)}"


# ==================== Gradio 界面 ====================

def build_ui():
    with gr.Blocks(title="智能简历/面试助手") as demo:
        gr.Markdown("""
        # 🎯 智能简历/面试助手

        基于大模型的智能求职辅助系统，帮助你优化简历、准备面试。

        **使用流程：** 上传简历 → 输入岗位 → 查看分析 → 模拟面试 → 生成报告
        """)

        # 状态变量
        resume_info_state = gr.State(value="")
        job_desc_state = gr.State(value="")
        questions_state = gr.State(value=[])
        current_question_idx_state = gr.State(value=0)
        interview_records_state = gr.State(value="")

        # ==================== Tab 1: 简历上传与解析 ====================
        with gr.Tab("📄 简历上传与解析"):
            gr.Markdown("### 上传你的简历，系统将自动解析关键信息")

            with gr.Row():
                with gr.Column(scale=1):
                    resume_file = gr.File(
                        label="上传简历（PDF/Word .docx）",
                        file_types=[".pdf", ".docx"]
                    )
                    parse_btn = gr.Button("🔍 解析简历", variant="primary")

                with gr.Column(scale=2):
                    resume_text_output = gr.Textbox(
                        label="简历文本内容",
                        lines=10,
                        interactive=False
                    )

            structured_info_output = gr.Textbox(
                label="结构化简历信息",
                lines=15,
                interactive=False
            )

            parse_btn.click(
                fn=upload_and_parse_resume,
                inputs=[resume_file],
                outputs=[resume_text_output, structured_info_output, resume_info_state, questions_state]
            )

        # ==================== Tab 2: 岗位匹配与优化 ====================
        with gr.Tab("🎯 岗位匹配与优化"):
            gr.Markdown("### 输入目标岗位，系统将分析匹配度并给出优化建议")

            job_description_input = gr.Textbox(
                label="目标岗位描述",
                placeholder="请输入岗位名称或粘贴完整岗位JD...\n例如：Python后端开发实习生，要求熟悉Flask/Django框架，了解MySQL数据库...",
                lines=5
            )

            match_btn = gr.Button("📊 开始分析", variant="primary")
            analysis_status_output = gr.Markdown("")

            with gr.Row():
                with gr.Column():
                    match_result_output = gr.Markdown(label="匹配度分析结果")

                with gr.Column():
                    optimization_output = gr.Markdown(label="简历优化建议")

            def prepare_analysis(resume_info, job_description):
                if not resume_info or not resume_info.strip():
                    return (
                        "请先上传并解析简历",
                        "",
                        job_description,
                        "未开始：请先在「简历上传与解析」标签页完成简历解析。"
                    )

                if not job_description or not job_description.strip():
                    return "请输入目标岗位描述", "", job_description, "未开始：请输入目标岗位描述。"

                return (
                    "正在分析岗位匹配，请稍候...",
                    "正在等待匹配分析完成后生成优化建议...",
                    job_description,
                    "已收到点击，正在调用大模型。若长时间停留在这里，说明 API 请求未及时返回。"
                )

            def run_analysis(resume_info, job_description):
                if not resume_info or not resume_info.strip():
                    return (
                        "请先上传并解析简历",
                        "",
                        job_description,
                        "未开始：请先在「简历上传与解析」标签页完成简历解析。"
                    )

                if not job_description or not job_description.strip():
                    return "请输入目标岗位描述", "", job_description, "未开始：请输入目标岗位描述。"

                match_result, optimization_result = analyze_job_match(resume_info, job_description)
                status = "分析完成。" if not match_result.startswith("分析失败：") else "分析失败，请查看左侧错误信息。"
                return (
                    match_result,
                    optimization_result,
                    job_description,
                    status
                )

            match_event = match_btn.click(
                fn=prepare_analysis,
                inputs=[resume_info_state, job_description_input],
                outputs=[
                    match_result_output,
                    optimization_output,
                    job_desc_state,
                    analysis_status_output
                ],
                show_progress="hidden"
            )
            match_event.then(
                fn=run_analysis,
                inputs=[resume_info_state, job_description_input],
                outputs=[
                    match_result_output,
                    optimization_output,
                    job_desc_state,
                    analysis_status_output
                ],
                show_progress="full"
            )

        # ==================== Tab 3: 模拟面试 ====================
        with gr.Tab("🎤 模拟面试"):
            gr.Markdown("### 根据你的简历和目标岗位，生成个性化面试问题")

            gen_questions_btn = gr.Button("🎯 生成面试问题", variant="primary")

            questions_display = gr.Markdown(label="面试问题列表")

            gr.Markdown("### 回答面试问题")

            with gr.Row():
                with gr.Column(scale=2):
                    current_question_display = gr.Textbox(
                        label="当前面试问题",
                        lines=2,
                        interactive=False
                    )
                    answer_input = gr.Textbox(
                        label="你的回答",
                        placeholder="请输入你的回答...",
                        lines=5
                    )

                with gr.Column(scale=1):
                    submit_answer_btn = gr.Button("✅ 提交回答", variant="primary")
                    next_question_btn = gr.Button("⏭️ 下一题")
                    prev_question_btn = gr.Button("⏮️ 上一题")

            feedback_output = gr.Markdown(label="回答点评")

            gr.Markdown("### 面试评估报告")
            report_btn = gr.Button("📋 生成面试评估报告", variant="primary")
            report_output = gr.Markdown(label="面试评估报告")

            # 面试记录显示
            interview_records_display = gr.Textbox(
                label="面试记录",
                lines=10,
                interactive=False,
                visible=False
            )

            # 生成问题
            def gen_questions(resume_info, job_desc):
                questions_text, questions_list = generate_interview_questions(resume_info, job_desc)
                if questions_list:
                    first_q = questions_list[0] if questions_list else ""
                    return questions_text, questions_list, first_q, 0, job_desc
                return questions_text, [], "", 0, job_desc

            gen_questions_btn.click(
                fn=gen_questions,
                inputs=[resume_info_state, job_description_input],
                outputs=[
                    questions_display,
                    questions_state,
                    current_question_display,
                    current_question_idx_state,
                    job_desc_state
                ]
            )

            # 切换问题
            def show_question(questions, idx, direction):
                if not questions:
                    return "暂无面试问题", idx
                if direction == "next":
                    new_idx = min(idx + 1, len(questions) - 1)
                else:
                    new_idx = max(idx - 1, 0)
                return questions[new_idx], new_idx

            next_question_btn.click(
                fn=lambda q, i: show_question(q, i, "next"),
                inputs=[questions_state, current_question_idx_state],
                outputs=[current_question_display, current_question_idx_state]
            )

            prev_question_btn.click(
                fn=lambda q, i: show_question(q, i, "prev"),
                inputs=[questions_state, current_question_idx_state],
                outputs=[current_question_display, current_question_idx_state]
            )

            # 提交回答
            def submit_answer(question, answer, resume_info, job_desc, records):
                feedback = evaluate_single_answer(question, answer, resume_info, job_desc)

                # 追加到面试记录
                record = f"## 面试问题\n{question}\n\n## 用户回答\n{answer}\n\n## 系统点评\n{feedback}\n\n---\n\n"
                new_records = records + record

                return feedback, new_records

            submit_answer_btn.click(
                fn=submit_answer,
                inputs=[
                    current_question_display,
                    answer_input,
                    resume_info_state,
                    job_desc_state,
                    interview_records_state
                ],
                outputs=[feedback_output, interview_records_state]
            )

            # 生成报告
            report_btn.click(
                fn=generate_final_report,
                inputs=[job_desc_state, interview_records_state],
                outputs=[report_output]
            )

    return demo


# ==================== 启动 ====================

if __name__ == "__main__":
    demo = build_ui()
    demo.launch(
        server_name="0.0.0.0",
        server_port=8080,
        share=False,
        show_error=True,
        theme=gr.themes.Soft()
    )
