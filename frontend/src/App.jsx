import React, { useState, useCallback, useEffect, useRef } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, FileSpreadsheet, AlertCircle, CheckCircle2, Download, Loader2, FileDown, ArrowRight, BarChart, FileText, Settings, Eye } from 'lucide-react';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://192.168.80.187:8000';

const Button = ({ className, variant = "default", children, ...props }) => {
  const variants = {
    default: "bg-blue-600 text-white hover:bg-blue-700",
    outline: "border border-blue-600 text-blue-600 hover:bg-blue-50",
    ghost: "hover:bg-slate-100 text-slate-900",
  };
  return (
    <button
      className={`inline-flex items-center justify-center rounded-md text-sm font-medium px-4 py-2 transition-colors ${variants[variant]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
};

function App() {
  const [step, setStep] = useState(1);
  const [subStep, setSubStep] = useState('config');
  const [file, setFile] = useState(null);
  const [fileId, setFileId] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [logs, setLogs] = useState([]);
  const [resultUrl, setResultUrl] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");
  const [previewData, setPreviewData] = useState(null);

  const [config, setConfig] = useState({
    ratio_g: 60,
    ratio_e: 15,
    format: 'docx'
  });
  const [reportPreview, setReportPreview] = useState('');
  const [markdownGenerated, setMarkdownGenerated] = useState(false);

  const logsEndRef = useRef(null);

  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  useEffect(() => {
    if (step === 4) {
      const container = document.getElementById('logs-container');
      container?.scrollTo(0, container.scrollHeight);
    }
  }, [step]);

  const onDrop = useCallback((acceptedFiles) => {
    const selected = acceptedFiles[0];
    if (selected) {
      setFile(selected);
      setErrorMsg("");
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'] },
    maxSize: 10 * 1024 * 1024,
    multiple: false,
    onDropRejected: (fileRejections) => {
      const error = fileRejections[0].errors[0];
      if (error.code === 'file-too-large') {
        setErrorMsg("文件过大（超过10MB），请拆分后上传");
      } else {
        setErrorMsg("仅支持 .xlsx 格式文件");
      }
    }
  });

  const handleUploadAndPreview = async () => {
    if (!file) return;

    setUploading(true);
    const currentLogs = ["正在上传并解析文件..."];
    setLogs(currentLogs);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const uploadRes = await fetch(`${API_BASE_URL}/api/upload-and-clean`, {
        method: 'POST',
        body: formData,
      });

      if (!uploadRes.ok) {
        const errorData = await uploadRes.json().catch(() => ({ detail: uploadRes.statusText }));
        throw new Error(errorData.detail || "上传失败");
      }

      const uploadData = await uploadRes.json();
      const newFileId = uploadData.file_id;
      setFileId(newFileId);

      currentLogs.push("文件上传完成", "正在预处理数据...");
      setLogs([...currentLogs]);

      if (uploadData.preview) {
        setPreviewData(uploadData.preview);
        currentLogs.push(
          "数据预处理完成",
          `识别到数据: ${uploadData.preview.students}名学生，${uploadData.preview.classes}个班级，${uploadData.preview.subjects}个科目`
        );
      } else {
        try {
          const previewRes = await fetch(`${API_BASE_URL}/api/preview-data?file_id=${newFileId}`);
          if (previewRes.ok) {
            const preview = await previewRes.json();
            setPreviewData(preview);
            currentLogs.push(
              "数据预处理完成",
              `识别到数据: ${preview.students}名学生，${preview.classes}个班级，${preview.subjects}个科目`
            );
          } else {
            setPreviewData({ students: '--', classes: '--', subjects: '--' });
            currentLogs.push("数据预处理完成");
          }
        } catch (e) {
          setPreviewData({ students: '--', classes: '--', subjects: '--' });
          currentLogs.push("数据预处理完成");
        }
      }

      setLogs([...currentLogs]);
      setStep(2);
    } catch (err) {
      setErrorMsg(err.message || "上传失败，请重试");
      setLogs([...currentLogs, `错误: ${err.message}`]);
    } finally {
      setUploading(false);
    }
  };

  const handleGeneratePreview = async () => {
    if (!fileId) return;

    setUploading(true);
    setLogs(["正在生成预览..."]);
    setProgress(0);
    setReportPreview('');
    setErrorMsg("");

    try {
      const eventSource = new EventSource(
        `${API_BASE_URL}/api/analyze-v2-stream?file_id=${fileId}&ratio_g=${config.ratio_g}&ratio_e=${config.ratio_e}&format=preview`
      );

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.step) {
            if (data.progress !== undefined) {
              setProgress(data.progress);
            }
          }
          if (data.message) {
            setLogs((prev) => [...prev, data.message]);
          }
          if (data.warning) {
            setLogs((prev) => [...prev, `⚠️ ${data.warning}`]);
          }
          if (data.info) {
            setLogs((prev) => [...prev, `ℹ️ ${data.info}`]);
          }
          if (data.error) {
            setErrorMsg(data.error);
            eventSource.close();
            setUploading(false);
          }
          if (data.report_preview) {
            setReportPreview(data.report_preview);
            setMarkdownGenerated(true);
          }
          if (data.step === 'preview_ready' && data.message) {
            eventSource.close();
            setUploading(false);
            setSubStep('preview');
          }
        } catch (e) {
          console.error('Failed to parse SSE data:', e);
        }
      };

      eventSource.onerror = (err) => {
        console.error('SSE error:', err);
        setErrorMsg("连接中断，请重试");
        eventSource.close();
        setUploading(false);
      };

    } catch (err) {
      setErrorMsg(err.message || "生成预览失败");
      setUploading(false);
    }
  };

  const handleGenerateReport = async () => {
    if (!fileId) return;

    setUploading(true);
    setLogs(["正在初始化分析..."]);
    setProgress(0);
    setResultUrl(null);
    setErrorMsg("");
    setStep(4);

    try {
      const eventSource = new EventSource(
        `${API_BASE_URL}/api/analyze-v2-stream?file_id=${fileId}&ratio_g=${config.ratio_g}&ratio_e=${config.ratio_e}&format=${config.format}`
      );

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.step) {
            if (data.progress !== undefined) {
              setProgress(data.progress);
            }
          }
          if (data.message) {
            setLogs((prev) => [...prev, data.message]);
          }
          if (data.warning) {
            setLogs((prev) => [...prev, `⚠️ ${data.warning}`]);
          }
          if (data.info) {
            setLogs((prev) => [...prev, `ℹ️ ${data.info}`]);
          }
          if (data.error) {
            setErrorMsg(data.error);
            eventSource.close();
            setUploading(false);
          }
          if (data.step === 'finished' && data.download_url) {
            setResultUrl(data.download_url);
            setProgress(100);
            eventSource.close();
            setUploading(false);
          }
        } catch (e) {
          console.error('Failed to parse SSE data:', e);
        }
      };

      eventSource.onerror = (err) => {
        console.error('SSE error:', err);
        setErrorMsg("连接中断，请重试");
        eventSource.close();
        setUploading(false);
      };

    } catch (err) {
      setErrorMsg(err.message || "生成报告失败");
      setUploading(false);
    }
  };

  const resetAll = () => {
    setStep(1);
    setFile(null);
    setFileId(null);
    setResultUrl(null);
    setErrorMsg("");
    setLogs([]);
    setProgress(0);
    setPreviewData(null);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 flex flex-col items-center justify-center p-4">
      <div className="w-full max-w-4xl">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-slate-800 mb-2">ScoreMaster AI</h1>
          <p className="text-slate-600">智能成绩分析助手 - 分步向导</p>
        </div>

        {/* Stepper */}
        <div className="flex items-center justify-center mb-8">
          {[1, 2, 3, 4].map((s) => (
            <React.Fragment key={s}>
              <div className={`flex items-center ${s > 1 ? 'ml-2' : ''}`}>
                <div className={`w-10 h-10 rounded-full flex items-center justify-center font-semibold transition-all ${
                  step >= s 
                    ? 'bg-blue-600 text-white' 
                    : 'bg-slate-200 text-slate-500'
                }`}>
                  {step > s ? <CheckCircle2 size={18} /> : s}
                </div>
                <div className="ml-2 text-sm font-medium text-slate-600">
                  {s === 1 && "上传数据"}
                  {s === 2 && "数据预览"}
                  {s === 3 && "报告配置"}
                  {s === 4 && "生成结果"}
                </div>
              </div>
              {s < 4 && <div className={`h-0.5 w-8 mx-2 ${step > s ? 'bg-blue-600' : 'bg-slate-200'}`} />}
            </React.Fragment>
          ))}
        </div>

        {/* Main Content */}
        <div className="bg-white rounded-xl shadow-lg p-8 mb-6">
          {step === 1 && (
            <div>
              <div className="flex items-center mb-6">
                <Upload className="mr-3 text-blue-600" />
                <h2 className="text-xl font-semibold">上传 Excel 成绩表</h2>
              </div>
              
              <div
                {...getRootProps()}
                className={`border-2 border-dashed rounded-lg p-12 text-center cursor-pointer transition-all ${
                  isDragActive ? 'border-blue-600 bg-blue-50' : 'border-slate-300 hover:border-blue-400'
                }`}
              >
                <input {...getInputProps()} />
                <FileSpreadsheet className="mx-auto mb-4 text-slate-400" size={48} />
                {file ? (
                  <div>
                    <p className="text-lg font-medium text-slate-700 mb-1">{file.name}</p>
                    <p className="text-sm text-slate-500">
                      {(file.size / 1024).toFixed(1)} KB
                    </p>
                  </div>
                ) : (
                  <div>
                    <p className="text-lg text-slate-700 mb-1">拖放文件至此，或点击选择</p>
                    <p className="text-sm text-slate-500">仅支持 .xlsx 格式，最大 10MB</p>
                  </div>
                )}
              </div>

              {errorMsg && (
                <div className="mt-4 p-3 bg-red-50 text-red-600 rounded-md flex items-start">
                  <AlertCircle className="mr-2 mt-0.5 flex-shrink-0" size={18} />
                  <span className="text-sm">{errorMsg}</span>
                </div>
              )}

              <div className="mt-6 flex justify-end">
                <Button
                  variant="default"
                  onClick={handleUploadAndPreview}
                  disabled={!file || uploading}
                >
                  {uploading ? <Loader2 className="mr-2 animate-spin" size={18} /> : <ArrowRight className="mr-2" size={18} />}
                  {uploading ? "解析中..." : "下一步：数据预览"}
                </Button>
              </div>
            </div>
          )}

          {step === 2 && (
            <div>
              <div className="flex items-center mb-6">
                <FileText className="mr-3 text-blue-600" />
                <h2 className="text-xl font-semibold">数据预览与确认</h2>
              </div>

              <div className="space-y-4 mb-6">
                <div className="p-4 bg-slate-50 rounded-lg">
                  <div className="grid grid-cols-3 gap-4 text-center">
                    <div>
                      <p className="text-2xl font-bold text-slate-800">{previewData?.students ?? '--'}</p>
                      <p className="text-sm text-slate-600">学生人数</p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold text-slate-800">{previewData?.classes ?? '--'}</p>
                      <p className="text-sm text-slate-600">班级数量</p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold text-slate-800">{previewData?.subjects ?? '--'}</p>
                      <p className="text-sm text-slate-600">科目数量</p>
                    </div>
                  </div>
                </div>

                <div className="flex justify-between items-center">
                  <p className="text-sm text-blue-800">
                    数据已成功清洗并解析。确认无误后，请配置报告参数。
                  </p>
                  <Button variant="outline" onClick={() => window.open(`${API_BASE_URL}/api/download-csv/${fileId}`)}>
                    <Download className="mr-2" size={16} />
                    下载清洗数据
                  </Button>
                </div>

                {previewData?.preview && previewData.preview.length > 0 && (
                  <div>
                    <h3 className="text-sm font-medium text-slate-700 mb-2">数据预览（前10行）</h3>
                    <div className="overflow-x-auto border rounded-lg">
                      <table className="min-w-full divide-y divide-slate-200">
                        <thead className="bg-slate-50">
                          <tr>
                            <th className="px-4 py-2 text-left text-xs font-medium text-slate-500 uppercase">学生姓名</th>
                            <th className="px-4 py-2 text-left text-xs font-medium text-slate-500 uppercase">班级</th>
                            <th className="px-4 py-2 text-left text-xs font-medium text-slate-500 uppercase">科目</th>
                            <th className="px-4 py-2 text-left text-xs font-medium text-slate-500 uppercase">分数</th>
                          </tr>
                        </thead>
                        <tbody className="bg-white divide-y divide-slate-200">
                          {previewData.preview.map((row, i) => (
                            <tr key={i}>
                              <td className="px-4 py-2 text-sm text-slate-900">{row.student_name}</td>
                              <td className="px-4 py-2 text-sm text-slate-900">{row.student_class}</td>
                              <td className="px-4 py-2 text-sm text-slate-900">{row.subject}</td>
                              <td className="px-4 py-2 text-sm text-slate-900">{row.value}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </div>

              <div className="flex justify-between">
                <Button variant="ghost" onClick={resetAll}>
                  重新上传
                </Button>
                <Button variant="default" onClick={() => setStep(3)}>
                  下一步：配置报告
                </Button>
              </div>
            </div>
          )}

          {step === 3 && (
            <div>
              <div className="flex items-center mb-6">
                <Settings className="mr-3 text-blue-600" />
                <h2 className="text-xl font-semibold">报告配置</h2>
              </div>

              {subStep === 'config' && (
                <div>
                  <div className="space-y-6 mb-6">
                    <div>
                      <label className="block text-sm font-medium text-slate-700 mb-2">动态及格线 (D-G) 比例</label>
                      <input
                        type="range"
                        min="50"
                        max="80"
                        value={config.ratio_g}
                        onChange={(e) => setConfig({...config, ratio_g: parseInt(e.target.value)})}
                        className="w-full"
                      />
                      <div className="flex justify-between text-sm text-slate-500 mt-1">
                        <span>50%</span>
                        <span className="font-semibold text-blue-600">{config.ratio_g}%</span>
                        <span>80%</span>
                      </div>
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-slate-700 mb-2">动态优秀线 (D-E) 比例</label>
                      <input
                        type="range"
                        min="10"
                        max="30"
                        value={config.ratio_e}
                        onChange={(e) => setConfig({...config, ratio_e: parseInt(e.target.value)})}
                        className="w-full"
                      />
                      <div className="flex justify-between text-sm text-slate-500 mt-1">
                        <span>10%</span>
                        <span className="font-semibold text-blue-600">{config.ratio_e}%</span>
                        <span>30%</span>
                      </div>
                    </div>
                  </div>

                  <div className="flex justify-between">
                    <Button variant="ghost" onClick={() => setStep(2)}>
                      上一步
                    </Button>
                    <Button variant="default" onClick={() => handleGeneratePreview()} disabled={uploading}>
                      {uploading ? <Loader2 className="mr-2 animate-spin" size={18} /> : <Eye className="mr-2" size={18} />}
                      {uploading ? "生成中..." : "生成预览"}
                    </Button>
                  </div>
                </div>
              )}

              {subStep === 'preview' && (
                <div>
                  <div className="mb-6">
                    <h3 className="text-lg font-semibold mb-3">AI 生成的分析报告预览</h3>
                    <div className="p-4 bg-slate-50 rounded-lg border h-96 overflow-auto">
                      <pre className="whitespace-pre-wrap font-mono text-sm text-slate-700">{reportPreview}</pre>
                    </div>
                  </div>

                  <div className="mb-6">
                    <label className="block text-sm font-medium text-slate-700 mb-3">选择报告格式</label>
                    <div className="flex gap-4">
                      <label className={`flex items-center p-4 border rounded-lg cursor-pointer transition-colors ${config.format === 'docx' ? 'border-blue-600 bg-blue-50' : 'border-slate-200'}`}>
                        <input
                          type="radio"
                          name="format"
                          value="docx"
                          checked={config.format === 'docx'}
                          onChange={(e) => setConfig({...config, format: e.target.value})}
                          className="mr-2"
                        />
                        <FileSpreadsheet className="mr-2 text-blue-600" size={18} />
                        <span className="font-medium">Word 文档</span>
                      </label>
                      <label className={`flex items-center p-4 border rounded-lg cursor-pointer transition-colors ${config.format === 'html' ? 'border-blue-600 bg-blue-50' : 'border-slate-200'}`}>
                        <input
                          type="radio"
                          name="format"
                          value="html"
                          checked={config.format === 'html'}
                          onChange={(e) => setConfig({...config, format: e.target.value})}
                          className="mr-2"
                        />
                        <FileText className="mr-2 text-blue-600" size={18} />
                        <span className="font-medium">HTML 文件</span>
                      </label>
                    </div>
                  </div>

                  <div className="flex justify-between">
                    <Button variant="default" onClick={() => setSubStep('config')}>
                      返回配置
                    </Button>
                    <Button variant="default" onClick={handleGenerateReport} disabled={uploading}>
                      {uploading ? <Loader2 className="mr-2 animate-spin" size={18} /> : <BarChart className="mr-2" size={18} />}
                      {uploading ? "生成中..." : "生成最终报告"}
                    </Button>
                  </div>
                </div>
              )}
            </div>
          )}

          {step === 4 && (
            <div>
              <div className="flex items-center mb-6">
                <FileDown className="mr-3 text-blue-600" />
                <h2 className="text-xl font-semibold">生成结果</h2>
              </div>

              {uploading ? (
                <div className="space-y-4">
                  <div className="w-full bg-slate-200 rounded-full h-2">
                    <div
                      className="bg-blue-600 h-2 rounded-full transition-all duration-500"
                      style={{ width: `${progress}%` }}
                    />
                  </div>
                  <div className="h-64 overflow-y-auto border rounded-lg bg-slate-50 p-4 space-y-2" id="logs-container">
                    {logs.slice(-20).map((log, i) => (
                      <div key={log + i} className="flex items-start text-sm text-slate-600">
                        <Loader2 className="mr-2 mt-0.5 flex-shrink-0 animate-spin" size={14} />
                        <span>{log}</span>
                      </div>
                    ))}
                    <div ref={logsEndRef} />
                    {logs.length > 20 && (
                      <div className="text-xs text-slate-400 text-center">
                        ...还有 {logs.length - 20} 条历史日志
                      </div>
                    )}
                  </div>
                  <p className="text-sm text-slate-500 text-center">请耐心等待，AI 正在分析数据并生成报告...</p>
                </div>
              ) : (
                <div className="text-center space-y-6">
                  <div className="w-20 h-20 bg-green-100 rounded-full flex items-center justify-center mx-auto">
                    <CheckCircle2 className="text-green-600" size={40} />
                  </div>
                  <h3 className="text-xl font-semibold text-slate-800">报告生成成功！</h3>
                  <p className="text-slate-600 mb-4">
                    您的智能成绩分析报告已准备就绪，包含深度数据分析、图表可视化及改进建议。
                  </p>
                  
                  <Button variant="default" onClick={() => window.open(resultUrl)} className="w-full max-w-xs">
                    <Download className="mr-2" size={18} />
                    下载分析报告
                  </Button>
                  
                  <Button variant="ghost" onClick={resetAll} className="mt-4">
                    分析其他文件
                  </Button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
