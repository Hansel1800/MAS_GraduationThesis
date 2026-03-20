import React, { useState } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faUsers, faComments, faRobot, faChartLine,
  faArrowTrendUp, faArrowTrendDown, faCircle,
  faGraduationCap, faBriefcase, faBookOpen,
  faScaleBalanced, faCalendarCheck, faSearch,
} from "@fortawesome/free-solid-svg-icons";

// ── Mini Chart (CSS bar chart) ────────────────────────────────────────────────
const MiniBarChart: React.FC<{ data: number[]; color: string }> = ({ data, color }) => {
  const max = Math.max(...data);
  return (
    <div className="flex items-end gap-1 h-12">
      {data.map((v, i) => (
        <div
          key={i}
          className="flex-1 rounded-sm transition-all"
          style={{
            height: `${(v / max) * 100}%`,
            background: color,
            opacity: i === data.length - 1 ? 1 : 0.4 + (i / data.length) * 0.5,
          }}
        />
      ))}
    </div>
  );
};

// Fake sparkline data
const CHAT_TREND   = [12, 19, 8, 24, 18, 32, 28, 41, 35, 50, 44, 58, 62, 55];
const USER_TREND   = [2, 5, 3, 8, 6, 11, 9, 14, 12, 16, 15, 19, 21, 18];
const ERR_TREND    = [1, 0, 2, 1, 0, 3, 1, 0, 0, 2, 1, 0, 1, 0];
const TOKEN_TREND  = [120, 230, 190, 310, 280, 420, 390, 510, 460, 590, 540, 670, 720, 680];

// ── KPI Card ─────────────────────────────────────────────────────────────────
interface KpiProps {
  icon: any; label: string; value: string; delta: string; up: boolean;
  chartData: number[]; chartColor: string; iconBg: string; iconColor: string;
}
const KpiCard: React.FC<KpiProps> = ({
  icon, label, value, delta, up, chartData, chartColor, iconBg, iconColor,
}) => (
  <div className="bg-white rounded-2xl p-5" style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}>
    <div className="flex items-start justify-between mb-3">
      <div
        className="w-10 h-10 rounded-xl flex items-center justify-center"
        style={{ background: iconBg }}
      >
        <FontAwesomeIcon icon={icon} style={{ color: iconColor, fontSize: "1rem" }} />
      </div>
      <span
        className="flex items-center gap-1 text-xs font-semibold px-2 py-0.5 rounded-full"
        style={{ background: up ? "#dcfce7" : "#fef2f2", color: up ? "#166534" : "#991b1b" }}
      >
        <FontAwesomeIcon icon={up ? faArrowTrendUp : faArrowTrendDown} style={{ fontSize: "0.6rem" }} />
        {delta}
      </span>
    </div>
    <div className="text-2xl font-bold text-slate-800 mb-0.5">{value}</div>
    <div className="text-xs text-slate-500 mb-3">{label}</div>
    <MiniBarChart data={chartData} color={chartColor} />
  </div>
);

// ── Agent Usage Donut (CSS) ────────────────────────────────────────────────────
const AGENTS = [
  { name: "Job Agent",         pct: 28, color: "#0891b2", icon: faBriefcase },
  { name: "Regulation Agent",  pct: 22, color: "#7c3aed", icon: faScaleBalanced },
  { name: "IT Study Agent",    pct: 18, color: "#16a34a", icon: faBookOpen },
  { name: "Research Agent",    pct: 16, color: "#ea580c", icon: faSearch },
  { name: "Scholarship Agent", pct: 10, color: "#db2777", icon: faGraduationCap },
  { name: "Plagiarism Agent",  pct:  6, color: "#d97706", icon: faRobot },
];

// ── Recent Activities - fake ──────────────────────────────────────────────────
const ACTIVITIES = [
  { time: "2 phút trước",  user: "Nguyễn Văn A", action: "Hỏi về học bổng Erasmus",   agent: "Scholarship", color: "#db2777" },
  { time: "5 phút trước",  user: "Trần Thu Hà",  action: "Upload CV tìm việc làm",    agent: "Job",         color: "#0891b2" },
  { time: "12 phút trước", user: "Lê Minh Đức",  action: "Hỏi quy chế đào tạo 2024", agent: "Regulation",  color: "#7c3aed" },
  { time: "18 phút trước", user: "Phạm Lan Anh", action: "Tìm paper AI for Finance",  agent: "Research",    color: "#ea580c" },
  { time: "25 phút trước", user: "Hoàng Văn B",  action: "Học Python với Mentor",     agent: "IT Study",    color: "#16a34a" },
  { time: "31 phút trước", user: "Nguyễn Thu C", action: "Check đạo văn luận văn",   agent: "Plagiarism",  color: "#d97706" },
];

// ── Service Status ─────────────────────────────────────────────────────────────
const SERVICES = [
  { name: "FastAPI Backend",  status: "online",   latency: "12ms"  },
  { name: "ChromaDB",         status: "online",   latency: "5ms"   },
  { name: "PostgreSQL",       status: "online",   latency: "3ms"   },
  { name: "MinIO",            status: "online",   latency: "8ms"   },
  { name: "n8n Automation",   status: "warning",  latency: "340ms" },
  { name: "Streamlit",        status: "online",   latency: "—"     },
];

// ── Main ──────────────────────────────────────────────────────────────────────
const Overview: React.FC = () => {
  return (
    <div className="p-6 min-h-screen" style={{ background: "#f0f2f5" }}>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold text-slate-800">Trang tổng quan</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Cập nhật lần cuối: {new Date().toLocaleString("vi-VN")}
          </p>
        </div>
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl" style={{ background: "#dcfce7", border: "1px solid #86efac" }}>
          <FontAwesomeIcon icon={faCircle} style={{ color: "#16a34a", fontSize: "0.5rem" }} />
          <span className="text-xs font-semibold" style={{ color: "#166534" }}>Hệ thống hoạt động bình thường</span>
        </div>
      </div>

      {/* ── KPI Row ── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <KpiCard icon={faComments}  label="Cuộc trò chuyện hôm nay" value="62"   delta="+18%"  up={true}  chartData={CHAT_TREND}  chartColor="#0891b2" iconBg="#eff6ff"  iconColor="#3b82f6" />
        <KpiCard icon={faUsers}     label="Người dùng hoạt động"    value="1,248" delta="+8.3%" up={true}  chartData={USER_TREND}  chartColor="#16a34a" iconBg="#f0fdf4"  iconColor="#16a34a" />
        <KpiCard icon={faRobot}     label="Lượt gọi Agent"          value="3,041" delta="+22%"  up={true}  chartData={TOKEN_TREND} chartColor="#7c3aed" iconBg="#faf5ff"  iconColor="#7c3aed" />
        <KpiCard icon={faChartLine} label="Lỗi hệ thống hôm nay"    value="3"     delta="-67%"  up={false} chartData={ERR_TREND}  chartColor="#dc2626" iconBg="#fef2f2"  iconColor="#dc2626" />
      </div>

      {/* ── Mid row: Agent Distribution + Activity ── */}
      <div className="grid grid-cols-3 gap-4 mb-4">
        
        {/* Agent distribution */}
        <div
          className="col-span-1 bg-white rounded-2xl p-5"
          style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}
        >
          <div className="font-bold text-slate-700 text-sm mb-4">🤖 Phân bổ Agent</div>
          <div className="space-y-3">
            {AGENTS.map((ag) => (
              <div key={ag.name}>
                <div className="flex items-center justify-between mb-1">
                  <div className="flex items-center gap-2">
                    <FontAwesomeIcon icon={ag.icon} style={{ color: ag.color, fontSize: "0.75rem" }} className="w-3" />
                    <span className="text-xs font-medium text-slate-600">{ag.name}</span>
                  </div>
                  <span className="text-xs font-bold" style={{ color: ag.color }}>{ag.pct}%</span>
                </div>
                <div className="h-1.5 rounded-full" style={{ background: "#f1f5f9" }}>
                  <div
                    className="h-1.5 rounded-full transition-all"
                    style={{ width: `${ag.pct}%`, background: ag.color }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Activity */}
        <div
          className="col-span-2 bg-white rounded-2xl p-5"
          style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}
        >
          <div className="font-bold text-slate-700 text-sm mb-4">⚡ Hoạt động gần đây</div>
          <div className="space-y-0">
            {ACTIVITIES.map((a, i) => (
              <div
                key={i}
                className="flex items-center gap-3 py-2.5 border-b last:border-0"
                style={{ borderColor: "#f8fafc" }}
              >
                <div
                  className="w-8 h-8 rounded-full flex items-center justify-center text-white font-bold text-xs flex-shrink-0"
                  style={{ background: a.color }}
                >
                  {a.user.split(" ").map(w => w[0]).slice(-2).join("")}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-slate-700 truncate">{a.user}</span>
                    <span
                      className="text-xs px-2 py-0.5 rounded-full font-medium flex-shrink-0"
                      style={{ background: `${a.color}18`, color: a.color }}
                    >
                      {a.agent}
                    </span>
                  </div>
                  <div className="text-xs text-slate-400 truncate">{a.action}</div>
                </div>
                <div className="text-xs text-slate-400 flex-shrink-0">{a.time}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ── Service Health Row ── */}
      <div
        className="bg-white rounded-2xl p-5"
        style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}
      >
        <div className="font-bold text-slate-700 text-sm mb-4">💓 Trạng thái dịch vụ</div>
        <div className="grid grid-cols-3 lg:grid-cols-6 gap-3">
          {SERVICES.map((svc) => (
            <div
              key={svc.name}
              className="rounded-xl p-3 text-center"
              style={{
                background: svc.status === "online" ? "#f0fdf4" : "#fefce8",
                border: `1px solid ${svc.status === "online" ? "#bbf7d0" : "#fde68a"}`,
              }}
            >
              <div
                className="w-2 h-2 rounded-full mx-auto mb-2"
                style={{ background: svc.status === "online" ? "#16a34a" : "#d97706" }}
              />
              <div className="text-xs font-semibold text-slate-700 leading-tight">{svc.name}</div>
              <div className="text-xs mt-1" style={{ color: svc.status === "online" ? "#16a34a" : "#d97706" }}>
                {svc.latency}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default Overview;