import React, { useState, useEffect, useCallback } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip as RechartsTooltip, ResponsiveContainer, Cell } from "recharts";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faRobot, faCircle, faCheck, faXmark,
  faTriangleExclamation, faRotateRight,
  faBriefcase, faScaleBalanced, faBookOpen, faSearch,
  faGraduationCap, faFileLines, faChartBar,
  faCalendarAlt, faUsers
} from "@fortawesome/free-solid-svg-icons";
import adminApi, { AgentStat, AgentLog } from "../apis/adminApi";

// ── Agent metadata mapping ────────────────────────────────────────────────────
const AGENT_META: Record<string, { name: string; icon: any; color: string }> = {
  job: { name: "Agent Tư vấn Việc làm", icon: faBriefcase, color: "#0891b2" },
  regulation: { name: "Agent Quy chế Đào tạo", icon: faScaleBalanced, color: "#7c3aed" },
  it_study: { name: "Agent Học tập CNTT", icon: faBookOpen, color: "#16a34a" },
  research: { name: "Agent Nghiên cứu Khoa học", icon: faSearch, color: "#ea580c" },
  scholarship: { name: "Agent Tư vấn Học bổng", icon: faGraduationCap, color: "#db2777" },
  hocbong: { name: "Agent Tư vấn Học bổng", icon: faGraduationCap, color: "#db2777" },
  plagiarism: { name: "Agent Kiểm tra Đạo văn", icon: faFileLines, color: "#d97706" },
  administrative: { name: "Agent Hành chính", icon: faBriefcase, color: "#0284c7" },
  sukien: { name: "Agent Sự kiện", icon: faCalendarAlt, color: "#f59e0b" },
  tuyendung: { name: "Agent Tuyển dụng", icon: faUsers, color: "#10b981" },
  course: { name: "Agent Tư vấn Khóa học", icon: faBookOpen, color: "#3b82f6" },
  chatbot: { name: "Agent Hỏi đáp Chung", icon: faRobot, color: "#64748b" },
  router: { name: "Agent Điều phối (Router)", icon: faRobot, color: "#94a3b8" },
};

function getAgentMeta(agentCode: string) {
  const key = Object.keys(AGENT_META).find(k =>
    agentCode.toLowerCase().includes(k)
  );
  return key ? AGENT_META[key] : { name: agentCode, icon: faRobot, color: "#64748b" };
}

const SUCCESS_COLOR = (rate: number) =>
  rate >= 98 ? "#16a34a" : rate >= 90 ? "#d97706" : "#dc2626";

// ── Skeleton ─────────────────────────────────────────────────────────────────
const Skeleton: React.FC<{ className?: string }> = ({ className = "" }) => (
  <div className={`animate-pulse rounded bg-slate-200 ${className}`} />
);

// ── Log style ─────────────────────────────────────────────────────────────────
const LOG_STYLE: Record<string, { bg: string; color: string; label: string }> = {
  info: { bg: "#dbeafe", color: "#1d4ed8", label: "INFO" },
  warn: { bg: "#fef9c3", color: "#854d0e", label: "WARN" },
  error: { bg: "#fee2e2", color: "#991b1b", label: "ERROR" },
};

// ── Main component ────────────────────────────────────────────────────────────
const AgentMonitor: React.FC = () => {
  const [agents, setAgents] = useState<AgentStat[]>([]);
  const [logs, setLogs] = useState<AgentLog[]>([]);
  const [selectedAgent, setSelectedAgent] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [logsLoading, setLogsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date>(new Date());

  const fetchStats = useCallback(async () => {
    try {
      setError(null);
      const data = await adminApi.getAgentStats();
      setAgents(data.agents);
      setLastUpdated(new Date());
    } catch (err: any) {
      setError(err.message || "Không thể tải dữ liệu agent");
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchLogs = useCallback(async (agentCode?: string) => {
    setLogsLoading(true);
    try {
      const data = await adminApi.getAgentLogs(agentCode, 50);
      setLogs(data.logs);
    } catch {
      setLogs([]);
    } finally {
      setLogsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchStats();
    fetchLogs();
    const interval = setInterval(() => {
      fetchStats();
      fetchLogs(selectedAgent ?? undefined);
    }, 30_000);
    return () => clearInterval(interval);
  }, [fetchStats, fetchLogs]);

  useEffect(() => {
    fetchLogs(selectedAgent ?? undefined);
  }, [selectedAgent, fetchLogs]);

  const handleRefresh = () => {
    setLoading(true);
    fetchStats();
    fetchLogs(selectedAgent ?? undefined);
  };

  // ── Totals from real data ──────────────────────────────────────────────────
  const totalCalls = agents.reduce((s, a) => s + a.calls, 0);
  const totalTokens = agents.reduce((s, a) => s + a.tokens_today, 0);
  const totalCost = agents.reduce((s, a) => s + a.cost_today, 0);
  const totalErrors = agents.reduce((s, a) => s + a.errors, 0);
  const maxCost = Math.max(...agents.map(a => a.cost_today), 0.001);

  return (
    <div className="p-6 min-h-screen" style={{ background: "#f0f2f5" }}>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: "linear-gradient(135deg,#0891b2,#7c3aed)" }}>
            <FontAwesomeIcon icon={faRobot} className="text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-800">Quản lý Agent</h1>
            <p className="text-xs text-slate-500">
              <FontAwesomeIcon icon={faCircle} style={{ color: "#16a34a", fontSize: "0.5rem" }} className="mr-1" />
              Live · Cập nhật mỗi 30s · {lastUpdated.toLocaleTimeString("vi-VN")}
            </p>
          </div>
        </div>
        <button
          onClick={handleRefresh}
          disabled={loading}
          className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold hover:bg-white transition-all"
          style={{ background: "#fff", border: "1px solid #e2e8f0", color: "#64748b" }}
        >
          <FontAwesomeIcon icon={faRotateRight} className={`text-xs ${loading ? "animate-spin" : ""}`} />
          Làm mới
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="flex items-center gap-3 p-4 rounded-xl mb-5" style={{ background: "#fef2f2", border: "1px solid #fecaca" }}>
          <FontAwesomeIcon icon={faTriangleExclamation} style={{ color: "#dc2626" }} />
          <span className="text-sm text-red-700">{error}</span>
          <button onClick={handleRefresh} className="ml-auto text-xs text-red-600 underline">Thử lại</button>
        </div>
      )}

      {/* ── Global KPIs ── */}
      <div className="grid grid-cols-4 gap-4 mb-5">
        {[
          { label: "Tổng lượt gọi hôm nay", value: loading ? "—" : totalCalls.toLocaleString("vi-VN"), sub: "Tất cả agents", color: "#0891b2", bg: "#eff6ff" },
          { label: "Tổng tokens tiêu thụ", value: loading ? "—" : `${(totalTokens / 1000).toFixed(1)}K`, sub: totalCost > 0 ? `≈ $${totalCost.toFixed(4)}` : "Miễn phí", color: "#7c3aed", bg: "#faf5ff" },
          { label: "Chi phí hôm nay", value: loading ? "—" : `$${totalCost.toFixed(4)}`, sub: "GPT-4o-mini rate", color: "#16a34a", bg: "#f0fdf4" },
          { label: "Tổng lỗi", value: loading ? "—" : totalErrors.toString(), sub: totalCalls > 0 ? `${((totalErrors / totalCalls) * 100).toFixed(1)}% error rate` : "Chưa có dữ liệu", color: "#dc2626", bg: "#fef2f2" },
        ].map((k, i) => (
          <div key={i} className="bg-white rounded-2xl p-5" style={{ border: "1px solid #e2e8f0" }}>
            <div className="text-xs text-slate-400 mb-1">{k.label}</div>
            {loading ? (
              <Skeleton className="h-8 w-24 mb-1" />
            ) : (
              <div className="text-2xl font-bold" style={{ color: k.color }}>{k.value}</div>
            )}
            <div className="text-xs text-slate-400 mt-1">{k.sub}</div>
          </div>
        ))}
      </div>

      {/* ── Agent Cards Grid ── */}
      <div className="grid grid-cols-3 gap-4 mb-5">
        {loading ? (
          Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="bg-white rounded-2xl p-5" style={{ border: "1px solid #e2e8f0" }}>
              <div className="flex items-center gap-2 mb-3">
                <Skeleton className="w-8 h-8 rounded-lg" />
                <div className="flex-1">
                  <Skeleton className="h-3 w-24 mb-1 rounded" />
                  <Skeleton className="h-2.5 w-16 rounded" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {Array.from({ length: 4 }).map((_, j) => (
                  <div key={j}>
                    <Skeleton className="h-2.5 w-12 mb-1 rounded" />
                    <Skeleton className="h-5 w-16 rounded" />
                  </div>
                ))}
              </div>
            </div>
          ))
        ) : agents.length === 0 ? (
          <div className="col-span-3 bg-white rounded-2xl p-10 text-center text-slate-400 text-sm" style={{ border: "1px solid #e2e8f0" }}>
            Chưa có dữ liệu agent. Hệ thống chưa ghi nhận lượt gọi nào.
          </div>
        ) : (
          agents.map(ag => {
            const meta = getAgentMeta(ag.agent_code);
            const successRate = ag.calls > 0 ? ((ag.success / ag.calls) * 100).toFixed(1) : "100.0";
            const isSelected = selectedAgent === ag.agent_code;
            const agStatus = ag.errors > ag.calls * 0.1 ? "warning" : ag.status === "active" ? "healthy" : "down";
            const statusIcon = agStatus === "healthy" ? faCheck : agStatus === "warning" ? faTriangleExclamation : faXmark;
            const statusColor = agStatus === "healthy" ? "#16a34a" : agStatus === "warning" ? "#d97706" : "#dc2626";
            const statusBg = agStatus === "healthy" ? "#dcfce7" : agStatus === "warning" ? "#fef9c3" : "#fee2e2";

            return (
              <div
                key={ag.id}
                onClick={() => setSelectedAgent(isSelected ? null : ag.agent_code)}
                className="bg-white rounded-2xl p-5 cursor-pointer transition-all"
                style={{
                  border: `2px solid ${isSelected ? meta.color : "#e2e8f0"}`,
                  boxShadow: isSelected ? `0 4px 20px ${meta.color}30` : "0 1px 4px rgba(0,0,0,0.06)",
                }}
              >
                {/* Card header */}
                <div className="flex items-center justify-between mb-3">
                  <div className="flex items-center gap-2">
                    <div className="w-8 h-8 rounded-lg flex items-center justify-center" style={{ background: `${meta.color}15` }}>
                      <FontAwesomeIcon icon={meta.icon} style={{ color: meta.color, fontSize: "0.85rem" }} />
                    </div>
                    <div>
                      <div className="text-sm font-bold text-slate-700">{meta.name || ag.name}</div>
                      <div className="text-xs text-slate-400">{ag.model}</div>
                    </div>
                  </div>
                  <span
                    className="flex items-center gap-1 text-xs font-semibold px-2 py-1 rounded-full"
                    style={{ background: statusBg, color: statusColor }}
                  >
                    <FontAwesomeIcon icon={statusIcon} style={{ fontSize: "0.6rem" }} />
                    {agStatus === "healthy" ? "OK" : agStatus === "warning" ? "Warn" : "Down"}
                  </span>
                </div>

                {/* Metrics */}
                <div className="grid grid-cols-2 gap-2 mb-2">
                  <div>
                    <div className="text-xs text-slate-400">Lượt gọi</div>
                    <div className="text-lg font-bold text-slate-800">{ag.calls.toLocaleString("vi-VN")}</div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-400">Tỷ lệ thành công</div>
                    <div className="text-lg font-bold" style={{ color: SUCCESS_COLOR(Number(successRate)) }}>
                      {successRate}%
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-400">Độ trễ TB</div>
                    <div className="text-sm font-semibold text-slate-700">
                      {ag.avg_latency >= 1000 ? `${(ag.avg_latency / 1000).toFixed(1)}s` : `${ag.avg_latency}ms`}
                    </div>
                  </div>
                  <div>
                    <div className="text-xs text-slate-400">Tokens hôm nay</div>
                    <div className="text-sm font-semibold text-slate-700">
                      {ag.tokens_today >= 1000 ? `${(ag.tokens_today / 1000).toFixed(1)}K` : ag.tokens_today}
                    </div>
                  </div>
                </div>

                {/* Messages today */}
                {ag.messages_today > 0 && (
                  <div className="text-xs text-slate-500 mt-1">
                    💬 {ag.messages_today} tin nhắn hôm nay
                  </div>
                )}

                {/* Cost */}
                <div className="mt-2 text-right text-xs text-slate-400">
                  Chi phí: <span className="font-semibold" style={{ color: "#16a34a" }}>${ag.cost_today.toFixed(4)}</span>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* ── Performance Charts ── */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4 mb-5">
        {/* Calls Chart */}
        <div className="bg-white rounded-2xl p-5 flex flex-col h-64" style={{ border: "1px solid #e2e8f0" }}>
          <div className="font-bold text-slate-700 text-xs mb-4 text-center">📊 Lượt gọi API</div>
          {loading || !agents.length ? <div className="text-xs text-slate-400 text-center m-auto">Không có dữ liệu</div> : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={[...agents].sort((a, b) => b.calls - a.calls).map(ag => ({ ...ag, displayName: getAgentMeta(ag.agent_code).name || ag.name }))} margin={{ top: 0, right: 0, left: -25, bottom: 0 }}>
                <XAxis dataKey="displayName" tick={{ fontSize: 10 }} tickFormatter={(val) => val.split(' ')[1] || val} />
                <YAxis tick={{ fontSize: 10 }} />
                <RechartsTooltip cursor={{ fill: "#f1f5f9" }} contentStyle={{ borderRadius: "8px", fontSize: "12px" }} />
                <Bar dataKey="calls" name="Lượt gọi" radius={[4, 4, 0, 0]}>
                  {agents.map((entry, index) => <Cell key={`cell-${index}`} fill={getAgentMeta(entry.agent_code).color} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Latency Chart */}
        <div className="bg-white rounded-2xl p-5 flex flex-col h-64" style={{ border: "1px solid #e2e8f0" }}>
          <div className="font-bold text-slate-700 text-xs mb-4 text-center">⚡ Độ trễ trung bình (ms)</div>
          {loading || !agents.length ? <div className="text-xs text-slate-400 text-center m-auto">Không có dữ liệu</div> : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={[...agents].sort((a, b) => b.avg_latency - a.avg_latency).map(ag => ({ ...ag, displayName: getAgentMeta(ag.agent_code).name || ag.name }))} margin={{ top: 0, right: 0, left: -25, bottom: 0 }}>
                <XAxis dataKey="displayName" tick={{ fontSize: 10 }} tickFormatter={(val) => val.split(' ')[1] || val} />
                <YAxis tick={{ fontSize: 10 }} />
                <RechartsTooltip cursor={{ fill: "#f1f5f9" }} contentStyle={{ borderRadius: "8px", fontSize: "12px" }} />
                <Bar dataKey="avg_latency" name="Độ trễ (ms)" radius={[4, 4, 0, 0]}>
                  {agents.map((entry, index) => <Cell key={`cell-${index}`} fill={getAgentMeta(entry.agent_code).color} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Tokens Chart */}
        <div className="bg-white rounded-2xl p-5 flex flex-col h-64" style={{ border: "1px solid #e2e8f0" }}>
          <div className="font-bold text-slate-700 text-xs mb-4 text-center">🪙 Token tiêu thụ</div>
          {loading || !agents.length ? <div className="text-xs text-slate-400 text-center m-auto">Không có dữ liệu</div> : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={[...agents].sort((a, b) => b.tokens_today - a.tokens_today).map(ag => ({ ...ag, displayName: getAgentMeta(ag.agent_code).name || ag.name }))} margin={{ top: 0, right: 0, left: -25, bottom: 0 }}>
                <XAxis dataKey="displayName" tick={{ fontSize: 10 }} tickFormatter={(val) => val.split(' ')[1] || val} />
                <YAxis tick={{ fontSize: 10 }} tickFormatter={(val) => val >= 1000 ? `${(val / 1000).toFixed(0)}k` : val} />
                <RechartsTooltip cursor={{ fill: "#f1f5f9" }} contentStyle={{ borderRadius: "8px", fontSize: "12px" }} />
                <Bar dataKey="tokens_today" name="Tokens" radius={[4, 4, 0, 0]}>
                  {agents.map((entry, index) => <Cell key={`cell-${index}`} fill={getAgentMeta(entry.agent_code).color} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>

        {/* Cost Chart */}
        <div className="bg-white rounded-2xl p-5 flex flex-col h-64" style={{ border: "1px solid #e2e8f0" }}>
          <div className="font-bold text-slate-700 text-xs mb-4 text-center">💲 Chi phí ($)</div>
          {loading || !agents.length ? <div className="text-xs text-slate-400 text-center m-auto">Không có dữ liệu</div> : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={[...agents].sort((a, b) => b.cost_today - a.cost_today).map(ag => ({ ...ag, displayName: getAgentMeta(ag.agent_code).name || ag.name }))} margin={{ top: 0, right: 0, left: -25, bottom: 0 }}>
                <XAxis dataKey="displayName" tick={{ fontSize: 10 }} tickFormatter={(val) => val.split(' ')[1] || val} />
                <YAxis tick={{ fontSize: 10 }} />
                <RechartsTooltip cursor={{ fill: "#f1f5f9" }} contentStyle={{ borderRadius: "8px", fontSize: "12px" }} />
                <Bar dataKey="cost_today" name="Chi phí ($)" radius={[4, 4, 0, 0]}>
                  {agents.map((entry, index) => <Cell key={`cell-${index}`} fill={getAgentMeta(entry.agent_code).color} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* ── Live Logs ── */}
      <div className="bg-white rounded-2xl p-5 mb-5" style={{ border: "1px solid #e2e8f0" }}>
        <div className="flex items-center justify-between mb-4">
          <div className="font-bold text-slate-700 text-sm">
            <FontAwesomeIcon icon={faCircle} style={{ color: "#16a34a", fontSize: "0.5rem" }} className="mr-2" />
            Live Logs {selectedAgent && <span className="text-xs font-normal text-slate-400 ml-1">— Lọc: {selectedAgent}</span>}
          </div>
          <div className="flex items-center gap-2">
            {selectedAgent && (
              <button
                onClick={() => setSelectedAgent(null)}
                className="text-xs text-slate-400 underline hover:text-slate-600"
              >
                Xem tất cả
              </button>
            )}
            <span className="text-xs text-slate-400">
              {logsLoading ? "Đang tải..." : `${logs.length} bản ghi gần nhất`}
            </span>
          </div>
        </div>
        <div className="space-y-1.5 max-h-96 overflow-y-auto pr-1 custom-scrollbar">
          {logsLoading ? (
            Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="flex items-center gap-2">
                <Skeleton className="h-4 w-16 rounded" />
                <Skeleton className="h-4 w-12 rounded" />
                <Skeleton className="h-4 flex-1 rounded" />
              </div>
            ))
          ) : logs.length === 0 ? (
            <div className="text-xs text-slate-400 text-center py-8">
              Chưa có log nào. Agent chưa xử lý yêu cầu nào.
            </div>
          ) : (
            logs.map((log, i) => {
              const ls = LOG_STYLE[log.level] || LOG_STYLE.info;
              const meta = getAgentMeta(log.agent_code);
              return (
                <div key={i} className="flex items-start gap-2 text-xs py-1 hover:bg-slate-50 px-2 rounded-md transition-colors">
                  <span className="text-slate-400 font-mono flex-shrink-0 pt-0.5">{log.time}</span>
                  <span
                    className="flex-shrink-0 px-1.5 py-0.5 rounded text-xs font-bold"
                    style={{ background: ls.bg, color: ls.color }}
                  >
                    {ls.label}
                  </span>
                  <span className="font-semibold flex-shrink-0" style={{ color: meta.color }}>
                    [{log.agent}]
                  </span>
                  <span className="text-slate-600 leading-relaxed break-all">{log.message}</span>
                  {log.latency_ms != null && (
                    <span className="flex-shrink-0 text-slate-400 bg-slate-100 px-1.5 py-0.5 rounded-full">{log.latency_ms}ms</span>
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
};

export default AgentMonitor;
