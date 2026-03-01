import React, { Component } from 'react';

/**
 * ErrorBoundary 组件 - 捕获 React 组件子树中的错误
 */
class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('ErrorBoundary caught an error:', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback || (
        <div className="min-h-screen flex items-center justify-center bg-slate-50">
          <div className="bg-white p-8 rounded-lg shadow-lg max-w-md w-full">
            <h2 className="text-xl font-semibold text-red-600 mb-4">出错了</h2>
            <p className="text-slate-700 mb-4">应用遇到了意外错误，请刷新页面试试。</p>
            {this.state.error && (
              <details className="mb-4">
                <summary className="text-sm text-slate-600 cursor-pointer">错误详情</summary>
                <pre className="mt-2 p-4 bg-slate-100 rounded text-sm text-slate-800 overflow-auto max-h-40">
                  {this.state.error.toString()}
                </pre>
              </details>
            )}
            <button
              onClick={() => window.location.reload()}
              className="w-full bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 transition-colors"
            >
              刷新页面
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

export default ErrorBoundary;
