from fastapi import FastAPI, UploadFile, File, HTTPException, Query, Request
from fastapi.responses import FileResponse, StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import shutil
import os
import json
import time
import pandas as pd
import asyncio
import httpx
import logging
import pathlib
from io import BytesIO
from typing import AsyncGenerator

from .core.config import settings
from .services.cleaner import DataCleaner
from .services.analyzer_v2 import ScoreAnalyzerV2 as ScoreAnalyzer
from .services.llm_reporter_new import LLMReporterV2
from .services.chart_generator import ChartGenerator
from .services.report_assembler import create_word_report, create_html_report, create_word_report_via_api
from .exceptions import (
    FileUploadError,
    DataValidationError,
    ScoreAnalysisError,
    LLMGenerationError
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="ScoreMaster AI API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

def validate_file_path(base_dir: str, filename: str) -> str:
    """Validate and resolve file path to prevent directory traversal."""
    file_path = (pathlib.Path(base_dir) / filename).resolve()
    base_path = pathlib.Path(base_dir).resolve()
    if not str(file_path).startswith(str(base_path)):
        raise HTTPException(400, "Invalid filename")
    return str(file_path)

async def validate_and_save_upload(file: UploadFile, temp_path: str) -> pd.DataFrame:
    """Unified file upload validation and save logic."""
    filename: str = file.filename or ""
    if not filename or not filename.endswith(".xlsx"):
        raise HTTPException(400, "仅支持 .xlsx 格式")

    os.makedirs(os.path.dirname(os.path.abspath(temp_path)), exist_ok=True)

    try:
        with open(temp_path, "wb") as buffer:
            size = 0
            while content := await file.read(1024 * 1024):
                size += len(content)
                if size > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
                    raise HTTPException(400, f"文件超过 {settings.MAX_UPLOAD_SIZE_MB}MB")
                buffer.write(content)
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(500, f"文件保存失败: {str(e)}")

    try:
        df = pd.read_excel(temp_path, nrows=5)
        if df.shape[1] > settings.MAX_EXCEL_COLUMNS:
            os.remove(temp_path)
            raise HTTPException(400, f"列数过多 ({df.shape[1]}列)，请控制在 {settings.MAX_EXCEL_COLUMNS} 列以内")
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(400, f"文件解析失败: {str(e)}")

    return df

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Custom HTTP exception handler."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": type(exc).__name__,
                "message": exc.detail
            }
        }
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler."""
    logger.error(f"Unexpected error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": type(exc).__name__,
                "message": str(exc) if settings.DEBUG else "Internal server error"
            }
        }
    )

@app.get("/api/health")
def health_check():
    return {"status": "ok"}

@app.get("/api/template")
def get_template():
    if not os.path.exists(settings.TEMPLATE_PATH):
        raise HTTPException(404, "Template file not found")
    return FileResponse(settings.TEMPLATE_PATH, filename="standard_score_template.xlsx")

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    temp_filename = f"upload_{file.filename}"
    temp_path = os.path.join(settings.UPLOAD_DIR, temp_filename)
    await validate_and_save_upload(file, temp_path)


@app.post("/api/upload-and-clean")
async def upload_and_clean(file: UploadFile = File(...)):
    file_id = file.filename or "unknown.xlsx"
    temp_path = os.path.join(settings.UPLOAD_DIR, file_id)
    await validate_and_save_upload(file, temp_path)

    try:
        cleaner = DataCleaner()
        df_clean = cleaner.process_file(temp_path)

        if df_clean.empty:
            raise HTTPException(400, "未能在文件中提取有效数据")

        csv_path = os.path.join(settings.REPORT_DIR, f"{file_id}.csv")
        df_clean.to_csv(csv_path, index=False)

        return {
            "status": "success",
            "file_id": file_id,
            "message": "数据清洗完成"
        }

    except Exception as e:
        raise HTTPException(500, f"数据清洗失败: {str(e)}")

@app.get("/api/preview-data")
def preview_data(file_id: str):
    csv_path = os.path.join(settings.REPORT_DIR, f"{file_id}.csv")

    if not os.path.exists(csv_path):
        raise HTTPException(404, "数据文件不存在，请先上传")

    try:
        df = pd.read_csv(csv_path)

        unique_students = df['student_name'].nunique() if 'student_name' in df.columns else 0
        unique_classes = df['class'].nunique() if 'class' in df.columns else len(df['student_class'].unique() if 'student_class' in df.columns else [])
        unique_subjects = df['subject'].nunique() if 'subject' in df.columns else 0

        preview_rows = df.head(10).to_dict(orient='records')

        import numpy as np
        for row in preview_rows:
            for key, value in row.items():
                if isinstance(value, float) and (np.isnan(value) or np.isinf(value)):
                    row[key] = None

        return {
            "status": "success",
            "stats": {
                "total_rows": len(df),
                "unique_subjects": df['subject'].unique().tolist(),
                "unique_classes": df['class'].unique().tolist() if 'class' in df.columns else []
            },
            "students": unique_students,
            "classes": unique_classes,
            "subjects": unique_subjects,
            "preview": preview_rows
        }

    except Exception as e:
        raise HTTPException(500, f"读取数据失败: {str(e)}")

@app.get("/api/download-csv/{filename}")
def download_csv(filename: str):
    if not filename.endswith('.csv'):
        filename += '.csv'

    file_path = validate_file_path(settings.REPORT_DIR, filename)

    if os.path.exists(file_path):
        return FileResponse(file_path, filename=filename)

    raise HTTPException(404, "文件不存在")

async def run_task_with_keep_alive(
    task,
    interval: float = 2.0
):
    """Execute task and yield keep-alive messages at intervals."""
    while not task.done():
        try:
            await asyncio.wait_for(asyncio.shield(task), timeout=interval)
            return
        except asyncio.TimeoutError:
            yield f"data: {json.dumps({'keep_alive': True})}\n\n"

    return

async def analyze_generator_v2(
    file_id: str,
    ratio_g: int = settings.DEFAULT_RATIO_G,
    ratio_e: int = settings.DEFAULT_RATIO_E,
    format: str = "docx"
):
    csv_path = os.path.join(settings.REPORT_DIR, f"{file_id}.csv")

    if not os.path.exists(csv_path):
        yield f"data: {json.dumps({'error': '数据文件不存在，请先上传'})}\n\n"
        return

    yield f"data: {json.dumps({'step': 'analyzing', 'message': '正在加载数据...', 'progress': 10})}\n\n"

    try:
        df_clean = pd.read_csv(csv_path)
        if df_clean.empty:
            yield f"data: {json.dumps({'error': '数据为空'})}\n\n"
            return
    except Exception as e:
        yield f"data: {json.dumps({'error': f'加载数据失败: {str(e)}'})}\n\n"
        return

    yield f"data: {json.dumps({'step': 'analyzing', 'message': '正在进行统计分析...', 'progress': 30})}\n\n"

    try:
        analyzer = ScoreAnalyzer(df_clean)

        loop = asyncio.get_running_loop()

        task = loop.run_in_executor(
            None,
            lambda: analyzer.calculate_dynamic_thresholds(
                ratio_g=ratio_g / 100,
                ratio_e=ratio_e / 100
            )
        )
        thresholds = await task

        task = loop.run_in_executor(None, analyzer.calculate_class_performance)
        class_perf = await task

        task = loop.run_in_executor(None, analyzer.get_text_summary)
        text_summary = await task

        yield f"data: {json.dumps({'step': 'analyzing', 'message': '统计分析完成！正在生成图表...', 'progress': 50})}\n\n"
    except Exception as e:
        yield f"data: {json.dumps({'error': f'分析失败: {str(e)}'})}\n\n"
        return

    try:
        chart_gen = ChartGenerator(analyzer)
        chart_paths, font_warning = chart_gen.generate_all()

        yield f"data: {json.dumps({'step': 'analyzing', 'message': '图表生成完成！AI 正在撰写分析报告...', 'progress': 60})}\n\n"
    except Exception as e:
        yield f"data: {json.dumps({'error': f'图表生成失败: {str(e)}'})}\n\n"
        return

    llm_text = ""
    try:
        llm_reporter = LLMReporterV2(analyzer)
        llm_text = await llm_reporter.generate_narrative_report(format='markdown')

        yield f"data: {json.dumps({'step': 'analyzing', 'message': 'AI 报告撰写完成！', 'progress': 75, 'report_preview': llm_text})}\n\n"
    except Exception as e:
        logger.warning(f"LLM report failed: {e}")
        llm_text = "（AI 分析报告生成失败，请参考统计数据）"
        yield f"data: {json.dumps({'step': 'analyzing', 'message': 'AI 报告撰写完成！', 'report_preview': llm_text, 'progress': 75})}\n\n"

    if format == 'preview':
        yield f"data: {json.dumps({'step': 'preview_ready', 'message': '预览已生成，请选择报告格式', 'progress': 75})}\n\n"
        return

    try:
        report_basename = os.path.splitext(file_id)[0]
        if format == 'docx':
            report_path = os.path.join(settings.REPORT_DIR, f"{report_basename}.docx")
            await create_word_report_via_api(llm_text, chart_paths, report_path)
        else:
            report_path = os.path.join(settings.REPORT_DIR, f"{report_basename}.html")
            await loop.run_in_executor(None, create_html_report, llm_text, chart_paths, report_path)

        download_url = f"/api/download/{os.path.basename(report_path)}"
        yield f"data: {json.dumps({'step': 'finished', 'message': '分析完成！', 'download_url': download_url, 'progress': 100})}\n\n"
    except Exception as e:
        yield f"data: {json.dumps({'error': f'报告生成失败: {str(e)}'})}\n\n"

@app.get("/api/analyze-v2-stream")
async def analyze_v2_stream(
    file_id: str,
    ratio_g: int = Query(settings.DEFAULT_RATIO_G, ge=settings.MIN_RATIO_G, le=settings.MAX_RATIO_G, description="D-G 比例（及格率）"),
    ratio_e: int = Query(settings.DEFAULT_RATIO_E, ge=settings.MIN_RATIO_E, le=settings.MAX_RATIO_E, description="D-E 比例（优秀率）"),
    format: str = Query("docx", description="报告格式: docx 或 html")
):
    return StreamingResponse(
        analyze_generator_v2(file_id, ratio_g, ratio_e, format),
        media_type="text/event-stream"
    )

@app.get("/api/download/{filename}")
def download_file(filename: str):
    file_path = validate_file_path(settings.REPORT_DIR, filename)
    if os.path.exists(file_path):
        return FileResponse(file_path, filename=filename)
    raise HTTPException(404, "File not found")

frontend_dist_path = os.path.join(settings.BASE_DIR, "..", "frontend", "dist")
frontend_dist_path = os.path.abspath(frontend_dist_path)

if os.path.exists(frontend_dist_path) and os.path.isdir(frontend_dist_path):
    app.mount("/", StaticFiles(directory=frontend_dist_path, html=True), name="frontend")
else:
    logger.warning(f"Frontend dist directory not found at {frontend_dist_path}")
    logger.info("The API will work, but the frontend UI will not be available.")

@app.get("/{path:path}")
def serve_spa(path: str):
    frontend_dist_path = os.path.abspath(os.path.join(settings.BASE_DIR, "..", "frontend", "dist"))
    index_path = os.path.join(frontend_dist_path, "index.html")

    if os.path.exists(index_path):
        return FileResponse(index_path)
    raise HTTPException(404, "Frontend not built - please run 'npm run build' in frontend/")

