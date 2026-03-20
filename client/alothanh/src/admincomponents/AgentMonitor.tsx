import React, { useState, useEffect } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faRobot, faCircle, faArrowTrendUp, faArrowTrendDown,
  faCheck, faXmark, faTriangleExclamation, faRotateRight,
  faBriefcase, faScaleBalanced, faBookOpen, faSearch,
  faGraduationCap, faFileLines, faChartBar,
} from "@fortawesome/free-solid-svg-icons";

// ── Agent config ──────────────────────────────────────────────────────────────
const AGENTS = [
  { id:"job",         name:"Job Agent",         icon:faBriefcase,      color:"#0891b2", model:"gpt-4o-mini", endpoint:"/agents/job/evaluate/stream" },
  { id:"regulation",  name:"Regulation Agent",  icon:faScaleBalanced,  color:"#7c3aed", model:"gpt-4o-mini", endpoint:"/agents/regulation/chat/stream" },
  { id:"it_study",    name:"IT Study Agent",    icon:faBookOpen,       color:"#16a34a", model:"gpt-4o-mini", endpoint:"/agents/itstudy/chat/stream" },
  { id:"research",    name:"Research Agent",    icon:faSearch,         color:"#ea580c", model:"gpt-4o-mini", endpoint:"/agents/research/chat/stream" },
  { id:"scholarship", name:"Scholarship Agent", icon:faGraduationCap,  color:"#db2777", model:"gpt-4o-mini", endpoint:"/agents/scholarship/chat/stream" },
  { id:"plagiarism",  name:"Plagiarism Agent",  icon:faFileLines,      color:"#d97706", model:"gpt-4o",      endpoint:"/agents/plagiarism/check" },
];

// ── Mock performance data ─────────────────────────────────────────────────────
const MOCK_STATS: Record<string, {
  calls: number; success: number; errors: number;
  avg_latency: number; tokens_today: number; cost_today: number;
  last_error?: string; status: "healthy" | "warning" | "down";
}> = {
  job:         { calls:412, success:399, errors:13, avg_latency:2840, tokens_today:128_450, cost_today:0.0128, status:"healthy" },
  regulation:  { calls:387, success:386, errors: 1, avg_latency:1620, tokens_today: 98_230, cost_today:0.0098, status:"healthy" },
  it_study:    { calls:256, success:248, errors: 8, avg_latency:3100, tokens_today: 84_760, cost_today:0.0085, status:"warning", last_error:"Mentor timeout x3 (14:23)" },
  research:    { calls:198, success:195, errors: 3, avg_latency:4200, tokens_today:156_890, cost_today:0.0157, status:"healthy" },
  scholarship: { calls:144, success:143, errors: 1, avg_latency:2200, tokens_today: 42_310, cost_today:0.0042, status:"healthy" },
  plagiarism:  { calls: 89, success: 72, errors:17, avg_latency:8900, tokens_today:230_780, cost_today:0.0693, status:"warning", last_error:"Semantic diff slow (>10s)" },
};

const SUCCESS_COLOR = (rate: number) => rate >= 98 ? "#16a34a" : rate >= 90 ? "#d97706" : "#dc2626";

// ── Mini Sparkline ─────────────────────────────────────────────────────────────
const Sparkline: React.FC<{ color: string }> = ({ color }) => {
  const pts = Array.from({ length: 12 }, () => 20 + Math.random() * 60);
  const max = Math.max(...pts);
  return (
    <div className="flex items-end gap-0.5 h-8 mt-2">
      {pts.map((v, i) => (
        <div key={i} className="flex-1 rounded-sm"
          style={{ height:`${(v/max)*100}%`, background:color, opacity:0.3+i/pts.length*0.7 }}/>
      ))}
    </div>
  );
};

// ── Log viewer ────────────────────────────────────────────────────────────────
const MOCK_LOGS = [
  { time:"14:52:10", level:"info",  agent:"Job",         msg:"CV parsed: 2,341 tokens. Initiated search." },
  { time:"14:52:08", level:"warn",  agent:"IT Study",    msg:"Mentor node timeout after 5.2s. Retry 1/3." },
  { time:"14:51:55", level:"info",  agent:"Regulation",  msg:"Hybrid search: BM25+Vector returned 8 chunks." },
  { time:"14:51:40", level:"info",  agent:"Research",    msg:"Tavily search: 5 papers found for 'NLP fintech'." },
  { time:"14:51:22", level:"error", agent:"Plagiarism",  msg:"Semantic diff score timed out (>10s). Fallback to SequenceMatcher." },
  { time:"14:51:10", level:"info",  agent:"Scholarship", msg:"Widget form submitted → n8n webhook triggered." },
  { time:"14:50:55", level:"info",  agent:"Job",         msg:"Link auditor: removed 3/10 low-quality links." },
  { time:"14:50:30", level:"warn",  agent:"IT Study",    msg:"Mentor node timeout after 5.1s. Retry 2/3." },
  { time:"14:50:15", level:"info",  agent:"Research",    msg:"PDF ingested: 24 chunks → ChromaDB collection research_papers." },
  { time:"14:49:58", level:"info",  agent:"Regulation",  msg:"Compliance guard approved response. Sent to user." },
];

const LOG_STYLE: Record<string, { bg: string; color: string; label: string }> = {
  info:  { bg:"#dbeafe", color:"#1d4ed8", label:"INFO" },
  warn:  { bg:"#fef9c3", color:"#854d0e", label:"WARN" },
  error: { bg:"#fee2e2", color:"#991b1b",  label:"ERROR" },
};

// ── Cost breakdown ─────────────────────────────────────────────────────────────
const computeTotals = () => {
  const totalTokens = Object.values(MOCK_STATS).reduce((s, a) => s + a.tokens_today, 0);
  const totalCost   = Object.values(MOCK_STATS).reduce((s, a) => s + a.cost_today, 0);
  const totalCalls  = Object.values(MOCK_STATS).reduce((s, a) => s + a.calls, 0);
  const totalErrors = Object.values(MOCK_STATS).reduce((s, a) => s + a.errors, 0);
  return { totalTokens, totalCost, totalCalls, totalErrors };
};

// ── Main component ────────────────────────────────────────────────────────────
const AgentMonitor: React.FC = () => {
  const [selectedAgent, setSelectedAgent] = useState<string | null>(null);
  const [tick, setTick] = useState(0);
  const now = new Date();
  const { totalTokens, totalCost, totalCalls, totalErrors } = computeTotals();

  // Simulated live clock
  useEffect(() => {
    const t = setInterval(() => setTick(p => p + 1), 5000);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="p-6 min-h-screen" style={{ background:"#f0f2f5" }}>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background:"linear-gradient(135deg,#0891b2,#7c3aed)" }}>
            <FontAwesomeIcon icon={faRobot} className="text-white"/>
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-800">Agent Monitor</h1>
            <p className="text-xs text-slate-500">
              <FontAwesomeIcon icon={faCircle} style={{ color:"#16a34a", fontSize:"0.5rem" }} className="mr-1"/>
              Live · Cập nhật mỗi 5s · {now.toLocaleTimeString("vi-VN")}
            </p>
          </div>
        </div>
        <button className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold hover:bg-white transition-all" style={{ background:"#fff", border:"1px solid #e2e8f0", color:"#64748b" }}>
          <FontAwesomeIcon icon={faRotateRight} className="text-xs"/>
          Làm mới
        </button>
      </div>

      {/* ── Global KPIs ── */}
      <div className="grid grid-cols-4 gap-4 mb-5">
        {[
          { label:"Tổng lượt gọi hôm nay", value:totalCalls.toLocaleString("vi-VN"), sub:"Tất cả agents", color:"#0891b2", bg:"#eff6ff" },
          { label:"Tổng tokens tiêu thụ",  value:`${(totalTokens/1000).toFixed(1)}K`,  sub:"≈ $"+totalCost.toFixed(4), color:"#7c3aed", bg:"#faf5ff" },
          { label:"Chi phí hôm nay",       value:`$${totalCost.toFixed(4)}`,            sub:"GPT-4o-mini rate", color:"#16a34a", bg:"#f0fdf4" },
          { label:"Tổng lỗi",              value:totalErrors,                           sub:`${((totalErrors/totalCalls)*100).toFixed(1)}% error rate`, color:"#dc2626", bg:"#fef2f2" },
        ].map((k,i) => (
          <div key={i} className="bg-white rounded-2xl p-5" style={{ border:"1px solid #e2e8f0" }}>
            <div className="text-xs text-slate-400 mb-1">{k.label}</div>
            <div className="text-2xl font-bold" style={{ color:k.color }}>{k.value}</div>
            <div className="text-xs text-slate-400 mt-1">{k.sub}</div>
          </div>
        ))}
      </div>

      {/* ── Agent Cards Grid ── */}
      <div className="grid grid-cols-3 gap-4 mb-5">
        {AGENTS.map(ag => {
          const st = MOCK_STATS[ag.id];
          const successRate = ((st.success / st.calls) * 100).toFixed(1);
          const isSelected = selectedAgent === ag.id;
          const statusIcon = st.status === "healthy" ? faCheck : st.status === "warning" ? faTriangleExclamation : faXmark;
          const statusColor = st.status === "healthy" ? "#16a34a" : st.status === "warning" ? "#d97706" : "#dc2626";
          const statusBg = st.status === "healthy" ? "#dcfce7" : st.status === "warning" ? "#fef9c3" : "#fee2e2";

          return (
            <div
              key={ag.id}
              onClick={() => setSelectedAgent(isSelected ? null : ag.id)}
              className="bg-white rounded-2xl p-5 cursor-pointer transition-all"
              style={{
                border: `2px solid ${isSelected ? ag.color : "#e2e8f0"}`,
                boxShadow: isSelected ? `0 4px 20px ${ag.color}30` : "0 1px 4px rgba(0,0,0,0.06)",
              }}
            >
              {/* Card header */}
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <div className="w-8 h-8 rounded-lg flex items-center justify-center" style={{ background:`${ag.color}15` }}>
                    <FontAwesomeIcon icon={ag.icon} style={{ color:ag.color, fontSize:"0.85rem" }}/>
                  </div>
                  <div>
                    <div className="text-sm font-bold text-slate-700">{ag.name}</div>
                    <div className="text-xs text-slate-400">{ag.model}</div>
                  </div>
                </div>
                <span className="flex items-center gap-1 text-xs font-semibold px-2 py-1 rounded-full" style={{ background:statusBg, color:statusColor }}>
                  <FontAwesomeIcon icon={statusIcon} style={{ fontSize:"0.6rem" }}/>
                  {st.status === "healthy" ? "OK" : st.status === "warning" ? "Warn" : "Down"}
                </span>
              </div>

              {/* Metrics */}
              <div className="grid grid-cols-2 gap-2 mb-2">
                <div>
                  <div className="text-xs text-slate-400">Lượt gọi</div>
                  <div className="text-lg font-bold text-slate-800">{st.calls}</div>
                </div>
                <div>
                  <div className="text-xs text-slate-400">Success rate</div>
                  <div className="text-lg font-bold" style={{ color:SUCCESS_COLOR(Number(successRate)) }}>{successRate}%</div>
                </div>
                <div>
                  <div className="text-xs text-slate-400">Avg latency</div>
                  <div className="text-sm font-semibold text-slate-700">{st.avg_latency >= 1000 ? (st.avg_latency/1000).toFixed(1)+"s" : st.avg_latency+"ms"}</div>
                </div>
                <div>
                  <div className="text-xs text-slate-400">Tokens/hôm nay</div>
                  <div className="text-sm font-semibold text-slate-700">{(st.tokens_today/1000).toFixed(1)}K</div>
                </div>
              </div>

              <Sparkline color={ag.color}/>

              {/* Error note */}
              {st.last_error && (
                <div className="mt-2 text-xs px-2 py-1 rounded-lg flex items-center gap-1.5" style={{ background:"#fef9c3", color:"#854d0e" }}>
                  <FontAwesomeIcon icon={faTriangleExclamation} style={{ fontSize:"0.6rem" }}/>
                  {st.last_error}
                </div>
              )}

              {/* Cost */}
              <div className="mt-2 text-right text-xs text-slate-400">
                Cost: <span className="font-semibold" style={{ color:"#16a34a" }}>${st.cost_today.toFixed(4)}</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* ── Cost Bar Chart (relative) ── */}
      <div className="grid grid-cols-3 gap-4 mb-5">
        <div className="col-span-1 bg-white rounded-2xl p-5" style={{ border:"1px solid #e2e8f0" }}>
          <div className="font-bold text-slate-700 text-sm mb-4">
            <FontAwesomeIcon icon={faChartBar} className="mr-2"/>Chi phí theo Agent (hôm nay)
          </div>
          {Object.entries(MOCK_STATS)
            .sort((a,b) => b[1].cost_today - a[1].cost_today)
            .map(([id, st]) => {
              const ag = AGENTS.find(a => a.id === id)!;
              const maxCost = Math.max(...Object.values(MOCK_STATS).map(s => s.cost_today));
              return (
                <div key={id} className="mb-3">
                  <div className="flex items-center justify-between mb-1">
                    <div className="flex items-center gap-2">
                      <FontAwesomeIcon icon={ag.icon} style={{ color:ag.color, fontSize:"0.7rem" }}/>
                      <span className="text-xs font-medium text-slate-600">{ag.name}</span>
                    </div>
                    <span className="text-xs font-bold" style={{ color:ag.color }}>${st.cost_today.toFixed(4)}</span>
                  </div>
                  <div className="h-2 rounded-full" style={{ background:"#f1f5f9" }}>
                    <div className="h-2 rounded-full transition-all" style={{ width:`${(st.cost_today/maxCost)*100}%`, background:ag.color }}/>
                  </div>
                </div>
              );
            })}
        </div>

        {/* ── Live Logs ── */}
        <div className="col-span-2 bg-white rounded-2xl p-5" style={{ border:"1px solid #e2e8f0" }}>
          <div className="flex items-center justify-between mb-4">
            <div className="font-bold text-slate-700 text-sm">
              <FontAwesomeIcon icon={faCircle} style={{ color:"#16a34a", fontSize:"0.5rem" }} className="mr-2"/>
              Live Logs
            </div>
            <span className="text-xs text-slate-400">Chỉ hiển thị 10 bản ghi gần nhất</span>
          </div>
          <div className="space-y-1.5 max-h-64 overflow-y-auto pr-1">
            {MOCK_LOGS.map((log, i) => {
              const ls = LOG_STYLE[log.level];
              return (
                <div key={i} className="flex items-start gap-2 text-xs">
                  <span className="text-slate-400 font-mono flex-shrink-0 pt-0.5">{log.time}</span>
                  <span className="flex-shrink-0 px-1.5 py-0.5 rounded text-xs font-bold" style={{ background:ls.bg, color:ls.color }}>{ls.label}</span>
                  <span className="font-semibold flex-shrink-0" style={{ color:AGENTS.find(a=>a.name.startsWith(log.agent))?.color || "#64748b" }}>[{log.agent}]</span>
                  <span className="text-slate-600 leading-relaxed">{log.msg}</span>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
};

export default AgentMonitor;
