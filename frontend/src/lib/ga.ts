/**
 * Google Analytics 4 事件追踪
 * 用法：trackEvent('conversion_success', { job_id: '123', duration_ms: 2500 })
 */

export type EventParams = Record<string, string | number | boolean | undefined>;

export function trackEvent(eventName: string, params?: EventParams) {
  // 仅在浏览器环境执行
  if (typeof window === 'undefined') return;
  
  // 检查 gtag 是否加载
  if (!window.gtag) {
    console.warn('GA4 gtag not loaded');
    return;
  }

  // 过滤掉 undefined 值
  const cleanParams = Object.fromEntries(
    Object.entries(params || {}).filter(([, v]) => v !== undefined)
  );

  // 发送事件到 GA4
  window.gtag('event', eventName, cleanParams);
  
  console.log(`📊 GA Event: ${eventName}`, cleanParams);
}

// 类型扩展（避免 TS 报错）
declare global {
  interface Window {
    gtag: (command: string, ...args: any[]) => void;
  }
}
