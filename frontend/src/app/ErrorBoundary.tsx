import { Component, type ErrorInfo, type ReactNode } from "react";

export class AppErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state = { error: null };

  static getDerivedStateFromError(error: Error) {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    if (import.meta.env.DEV) console.error("App render error", error, info.componentStack);
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <main className="not-found-page">
        <span>页面异常</span>
        <h1>这一页暂时没有加载完成。</h1>
        <p>已保存的数据不会被这次渲染错误删除。你可以重新加载或返回首页。</p>
        <div style={{ display: "flex", gap: 8 }}>
          <button className="button-secondary" type="button" onClick={() => window.location.reload()}>
            重新加载
          </button>
          <a className="button-primary" href="/">返回首页</a>
        </div>
      </main>
    );
  }
}
