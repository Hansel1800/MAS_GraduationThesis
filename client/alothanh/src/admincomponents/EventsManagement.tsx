import React, { useState } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faCalendarAlt, faGraduationCap, faPlus, faEye, faPencil, faTrash,
  faMagnifyingGlass, faCalendarCheck, faUsers, faXmark,
  faImage, faLink, faToggleOn, faToggleOff, faCheck,
  faClock, faMapMarkerAlt, faTag,
} from "@fortawesome/free-solid-svg-icons";

// ── Types ─────────────────────────────────────────────────────────────────────
type SubTab = "events" | "scholarships";

interface EventItem {
  id: string; title: string; date: string; location: string;
  capacity: number; registered: number; status: "upcoming" | "ongoing" | "ended";
  category: string; banner_url?: string; credit_points: number;
}

interface ScholarshipItem {
  id: string; title: string; provider: string; amount: string;
  deadline: string; gpa_required: number; status: "open" | "closed";
  applicants: number; category: "internal" | "external"; banner_url?: string;
}

// ── Mock data ─────────────────────────────────────────────────────────────────
const MOCK_EVENTS: EventItem[] = [
  { id:"1", title:"Workshop AI in Finance 2026",          date:"2026-03-25", location:"Hội trường A1",    capacity:200, registered:142, status:"upcoming", category:"AI/Tech",      credit_points:3 },
  { id:"2", title:"Hội thảo Khởi nghiệp HVNH",           date:"2026-03-20", location:"Hội trường B2",    capacity:150, registered:150, status:"ongoing",  category:"Kinh doanh",   credit_points:2 },
  { id:"3", title:"English Career Day 2026",              date:"2026-02-28", location:"Sân vận động",      capacity:500, registered:430, status:"ended",    category:"Kỹ năng mềm",  credit_points:5 },
  { id:"4", title:"Cuộc thi làm giàu từ chứng khoán",    date:"2026-04-10", location:"Online (Zoom)",     capacity:300, registered: 67, status:"upcoming", category:"Tài chính",    credit_points:4 },
  { id:"5", title:"Tech Talk: Blockchain & Fintech",      date:"2026-04-18", location:"Hall C, tầng 3",    capacity:100, registered: 31, status:"upcoming", category:"AI/Tech",      credit_points:3 },
];

const MOCK_SCHOLARSHIPS: ScholarshipItem[] = [
  { id:"1", title:"Học bổng Khuyến khích học tập HK2/2025", provider:"HVNH",             amount:"3,000,000đ/kỳ", deadline:"2026-03-31", gpa_required:3.2, status:"open",   applicants: 89, category:"internal" },
  { id:"2", title:"Học bổng Chính phủ Hàn Quốc (GKS)",     provider:"KOICA",             amount:"Full Scholarship", deadline:"2026-04-15", gpa_required:3.5, status:"open",   applicants: 24, category:"external" },
  { id:"3", title:"Erasmus+ Study Exchange 2026",           provider:"EU Commission",     amount:"€800/tháng",      deadline:"2026-02-28", gpa_required:3.0, status:"closed", applicants:156, category:"external" },
  { id:"4", title:"Quỹ Sinh viên tài năng HVNH",           provider:"HVNH Foundation",   amount:"5,000,000đ",      deadline:"2026-05-01", gpa_required:3.6, status:"open",   applicants: 12, category:"internal" },
  { id:"5", title:"Học bổng VinGroup 2026",                 provider:"VinGroup",          amount:"Full + Living",   deadline:"2026-04-30", gpa_required:3.7, status:"open",   applicants: 41, category:"external" },
];

// ── Helpers ───────────────────────────────────────────────────────────────────
const STATUS_EVENT: Record<string, { label: string; bg: string; color: string }> = {
  upcoming: { label: "Sắp diễn ra", bg: "#dbeafe", color: "#1d4ed8" },
  ongoing:  { label: "Đang diễn ra", bg: "#dcfce7", color: "#166534" },
  ended:    { label: "Đã kết thúc",  bg: "#f1f5f9", color: "#64748b" },
};

const STATUS_SCHOLARSHIP: Record<string, { label: string; bg: string; color: string }> = {
  open:   { label: "Đang mở",    bg: "#dcfce7", color: "#166534" },
  closed: { label: "Đã đóng",   bg: "#fee2e2", color: "#991b1b" },
};

const CAT_SCHOLARSHIP: Record<string, { label: string; bg: string; color: string }> = {
  internal: { label: "Nội bộ HVNH", bg: "#ede9fe", color: "#6d28d9" },
  external: { label: "Ngoài trường", bg: "#ffedd5", color: "#c2410c" },
};

const ProgressBar: React.FC<{ value: number; max: number; color: string }> = ({ value, max, color }) => (
  <div className="mt-1 h-1.5 rounded-full" style={{ background: "#f1f5f9" }}>
    <div
      className="h-1.5 rounded-full transition-all"
      style={{ width: `${Math.min((value / max) * 100, 100)}%`, background: color }}
    />
  </div>
);

// ── Event Create/Edit Modal ────────────────────────────────────────────────────
const EventModal: React.FC<{ onClose: () => void }> = ({ onClose }) => {
  const [form, setForm] = useState({ title:"", date:"", location:"", capacity:"", category:"", credit_points:"", description:"" });
  return (
    <>
      <div className="fixed inset-0 z-50" style={{ background:"rgba(15,23,42,0.55)", backdropFilter:"blur(3px)" }} onClick={onClose}/>
      <div className="fixed z-50 bg-white rounded-2xl shadow-2xl overflow-hidden flex flex-col"
        style={{ top:"50%", left:"50%", transform:"translate(-50%,-50%)", width:540, maxHeight:"90vh", animation:"fadeScaleIn 0.2s ease-out" }}>
        <div className="flex items-center justify-between px-6 py-4 border-b flex-shrink-0" style={{ borderColor:"#e2e8f0" }}>
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl flex items-center justify-center" style={{ background:"linear-gradient(135deg,#0891b2,#7c3aed)" }}>
              <FontAwesomeIcon icon={faCalendarAlt} className="text-white text-sm"/>
            </div>
            <div>
              <h2 className="font-bold text-slate-800 text-base">Tạo sự kiện mới</h2>
              <p className="text-xs text-slate-400">Điền thông tin sự kiện bên dưới</p>
            </div>
          </div>
          <button onClick={onClose} className="w-8 h-8 rounded-lg flex items-center justify-center text-slate-400 hover:bg-slate-100 transition-all">
            <FontAwesomeIcon icon={faXmark}/>
          </button>
        </div>
        <div className="overflow-y-auto flex-1 px-6 py-5">
          <div className="grid grid-cols-2 gap-4">
            {[
              { label:"Tên sự kiện", key:"title", col:2, placeholder:"VD: Workshop AI in Finance" },
              { label:"Ngày diễn ra", key:"date", col:1, placeholder:"", type:"date" },
              { label:"Địa điểm", key:"location", col:1, placeholder:"Hội trường A1" },
              { label:"Sức chứa (người)", key:"capacity", col:1, placeholder:"200", type:"number" },
              { label:"Điểm rèn luyện", key:"credit_points", col:1, placeholder:"3", type:"number" },
              { label:"Thể loại", key:"category", col:2, placeholder:"AI/Tech, Kinh doanh, Kỹ năng mềm..." },
            ].map((f) => (
              <div key={f.key} className={`col-span-${f.col}`}>
                <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">{f.label}</label>
                <input
                  type={f.type || "text"}
                  placeholder={f.placeholder}
                  value={(form as any)[f.key]}
                  onChange={(e) => setForm(p => ({...p, [f.key]: e.target.value}))}
                  className="w-full px-3 py-2.5 text-sm rounded-xl outline-none"
                  style={{ border:"1.5px solid #e2e8f0", color:"#334155" }}
                  onFocus={(e) => e.target.style.borderColor="#0891b2"}
                  onBlur={(e) => e.target.style.borderColor="#e2e8f0"}
                />
              </div>
            ))}
            <div className="col-span-2">
              <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Mô tả</label>
              <textarea rows={3} placeholder="Mô tả chi tiết sự kiện..."
                className="w-full px-3 py-2.5 text-sm rounded-xl outline-none resize-none"
                style={{ border:"1.5px solid #e2e8f0", color:"#334155" }}
                onFocus={(e) => e.target.style.borderColor="#0891b2"}
                onBlur={(e) => e.target.style.borderColor="#e2e8f0"}
              />
            </div>
          </div>
        </div>
        <div className="px-6 py-4 border-t flex gap-3 flex-shrink-0" style={{ borderColor:"#e2e8f0" }}>
          <button className="flex-1 py-2.5 rounded-xl text-white text-sm font-bold hover:opacity-90" style={{ background:"linear-gradient(135deg,#0891b2,#0284c7)" }}>
            <FontAwesomeIcon icon={faCheck} className="mr-2"/>Tạo sự kiện
          </button>
          <button onClick={onClose} className="px-5 py-2.5 rounded-xl text-sm font-semibold hover:bg-slate-100" style={{ color:"#64748b", border:"1.5px solid #e2e8f0" }}>Hủy</button>
        </div>
      </div>
      <style>{`@keyframes fadeScaleIn{from{opacity:0;transform:translate(-50%,-50%) scale(0.92)}to{opacity:1;transform:translate(-50%,-50%) scale(1)}}`}</style>
    </>
  );
};

// ── Main ─────────────────────────────────────────────────────────────────────
const EventsManagement: React.FC = () => {
  const [subTab, setSubTab] = useState<SubTab>("events");
  const [search, setSearch] = useState("");
  const [showModal, setShowModal] = useState(false);

  const filteredEvents = MOCK_EVENTS.filter(e =>
    e.title.toLowerCase().includes(search.toLowerCase()) ||
    e.category.toLowerCase().includes(search.toLowerCase())
  );

  const filteredScholarships = MOCK_SCHOLARSHIPS.filter(s =>
    s.title.toLowerCase().includes(search.toLowerCase()) ||
    s.provider.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="p-6 min-h-screen" style={{ background:"#f0f2f5" }}>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background:"linear-gradient(135deg,#0891b2,#7c3aed)" }}>
            <FontAwesomeIcon icon={subTab==="events" ? faCalendarAlt : faGraduationCap} className="text-white"/>
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-800">Học bổng & Sự kiện</h1>
            <p className="text-xs text-slate-500">Quản lý sự kiện và chương trình học bổng</p>
          </div>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-2 px-4 py-2.5 rounded-xl text-white text-sm font-semibold shadow-sm hover:opacity-90 active:scale-95 transition-all"
          style={{ background:"linear-gradient(135deg,#0891b2,#0284c7)" }}
        >
          <FontAwesomeIcon icon={faPlus}/>
          {subTab==="events" ? "Tạo sự kiện" : "Thêm học bổng"}
        </button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4 mb-5">
        {subTab==="events" && [
          { label:"Tổng sự kiện",    value: MOCK_EVENTS.length,                                      bg:"#eff6ff", color:"#3b82f6", icon:faCalendarAlt        },
          { label:"Sắp diễn ra",    value: MOCK_EVENTS.filter(e=>e.status==="upcoming").length,        bg:"#dbeafe", color:"#1d4ed8", icon:faClock              },
          { label:"Đang diễn ra",   value: MOCK_EVENTS.filter(e=>e.status==="ongoing").length,         bg:"#dcfce7", color:"#16a34a", icon:faCalendarCheck      },
          { label:"Tổng đăng ký",   value: MOCK_EVENTS.reduce((s,e)=>s+e.registered,0),               bg:"#faf5ff", color:"#7c3aed", icon:faUsers              },
        ].map((s,i) => (
          <div key={i} className="bg-white rounded-2xl p-4 flex items-center gap-3" style={{ border:"1px solid #e2e8f0" }}>
            <div className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0" style={{ background:s.bg }}>
              <FontAwesomeIcon icon={s.icon} style={{ color:s.color }}/>
            </div>
            <div>
              <div className="text-xs text-slate-500">{s.label}</div>
              <div className="text-xl font-bold text-slate-800">{s.value}</div>
            </div>
          </div>
        ))}
        {subTab==="scholarships" && [
          { label:"Tổng học bổng",  value: MOCK_SCHOLARSHIPS.length,                                  bg:"#eff6ff", color:"#3b82f6", icon:faGraduationCap      },
          { label:"Đang mở",        value: MOCK_SCHOLARSHIPS.filter(s=>s.status==="open").length,      bg:"#dcfce7", color:"#16a34a", icon:faToggleOn           },
          { label:"Nội bộ HVNH",    value: MOCK_SCHOLARSHIPS.filter(s=>s.category==="internal").length, bg:"#ede9fe", color:"#6d28d9", icon:faTag               },
          { label:"Tổng đơn nộp",   value: MOCK_SCHOLARSHIPS.reduce((s,e)=>s+e.applicants,0),          bg:"#faf5ff", color:"#7c3aed", icon:faUsers              },
        ].map((s,i) => (
          <div key={i} className="bg-white rounded-2xl p-4 flex items-center gap-3" style={{ border:"1px solid #e2e8f0" }}>
            <div className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0" style={{ background:s.bg }}>
              <FontAwesomeIcon icon={s.icon} style={{ color:s.color }}/>
            </div>
            <div>
              <div className="text-xs text-slate-500">{s.label}</div>
              <div className="text-xl font-bold text-slate-800">{s.value}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Sub-tabs + search */}
      <div className="bg-white rounded-2xl mb-4 overflow-hidden" style={{ border:"1px solid #e2e8f0" }}>
        <div className="flex items-center justify-between px-5 py-3 border-b" style={{ borderColor:"#f1f5f9" }}>
          {/* Sub tabs */}
          <div className="flex items-center gap-1 rounded-xl p-1" style={{ background:"#f1f5f9" }}>
            {([
              { key:"events", label:"🗓️ Sự kiện", count:MOCK_EVENTS.length },
              { key:"scholarships", label:"🎓 Học bổng", count:MOCK_SCHOLARSHIPS.length },
            ] as const).map(t => (
              <button key={t.key} onClick={() => setSubTab(t.key as SubTab)}
                className="px-4 py-1.5 rounded-lg text-sm font-semibold transition-all"
                style={{ background:subTab===t.key?"#0891b2":"transparent", color:subTab===t.key?"#fff":"#64748b" }}>
                {t.label}
                <span className="ml-1.5 text-xs opacity-70">({t.count})</span>
              </button>
            ))}
          </div>
          {/* Search */}
          <div className="relative">
            <FontAwesomeIcon icon={faMagnifyingGlass} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-xs"/>
            <input type="text" placeholder="Tìm kiếm..." value={search} onChange={e => setSearch(e.target.value)}
              className="pl-8 pr-4 py-2 text-sm rounded-xl outline-none w-56"
              style={{ border:"1.5px solid #e2e8f0", color:"#334155" }}
              onFocus={e => e.target.style.borderColor="#0891b2"}
              onBlur={e => e.target.style.borderColor="#e2e8f0"}
            />
          </div>
        </div>

        {/* ── Events Table ── */}
        {subTab==="events" && (
          <table className="w-full">
            <thead>
              <tr style={{ background:"#f8fafc", borderBottom:"1px solid #e2e8f0" }}>
                {["Sự kiện", "Ngày", "Địa điểm", "Đăng ký", "Điểm RL", "Trạng thái", ""].map(h => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider" style={{ color:"#64748b" }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filteredEvents.map(ev => {
                const st = STATUS_EVENT[ev.status];
                return (
                  <tr key={ev.id} className="border-b hover:bg-slate-50 transition-colors" style={{ borderColor:"#f1f5f9" }}>
                    <td className="px-4 py-3">
                      <div className="font-semibold text-sm text-slate-700">{ev.title}</div>
                      <span className="text-xs px-2 py-0.5 rounded-full" style={{ background:"#f1f5f9", color:"#64748b" }}>{ev.category}</span>
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-500">
                      <FontAwesomeIcon icon={faClock} className="mr-1 text-xs"/>
                      {new Date(ev.date).toLocaleDateString("vi-VN")}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      <FontAwesomeIcon icon={faMapMarkerAlt} className="mr-1"/>
                      {ev.location}
                    </td>
                    <td className="px-4 py-3" style={{ minWidth:120 }}>
                      <div className="text-xs font-semibold text-slate-600">{ev.registered}/{ev.capacity}</div>
                      <ProgressBar value={ev.registered} max={ev.capacity}
                        color={ev.registered >= ev.capacity ? "#dc2626" : "#0891b2"}/>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-sm font-bold" style={{ color:"#7c3aed" }}>+{ev.credit_points}</span>
                      <span className="text-xs text-slate-400 ml-1">điểm</span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-xs font-semibold px-2.5 py-1 rounded-full" style={{ background:st.bg, color:st.color }}>{st.label}</span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-1">
                        <button className="w-7 h-7 rounded-lg flex items-center justify-center hover:bg-blue-50 transition-all" style={{ color:"#3b82f6" }}><FontAwesomeIcon icon={faEye} className="text-xs"/></button>
                        <button className="w-7 h-7 rounded-lg flex items-center justify-center hover:bg-amber-50 transition-all" style={{ color:"#f59e0b" }}><FontAwesomeIcon icon={faPencil} className="text-xs"/></button>
                        <button className="w-7 h-7 rounded-lg flex items-center justify-center hover:bg-red-50 transition-all" style={{ color:"#dc2626" }}><FontAwesomeIcon icon={faTrash} className="text-xs"/></button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}

        {/* ── Scholarships Table ── */}
        {subTab==="scholarships" && (
          <table className="w-full">
            <thead>
              <tr style={{ background:"#f8fafc", borderBottom:"1px solid #e2e8f0" }}>
                {["Học bổng", "Nhà tài trợ", "Giá trị", "Hạn nộp", "GPA tối thiểu", "Đơn đã nộp", "Trạng thái", ""].map(h => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider" style={{ color:"#64748b" }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filteredScholarships.map(sc => {
                const st = STATUS_SCHOLARSHIP[sc.status];
                const cat = CAT_SCHOLARSHIP[sc.category];
                return (
                  <tr key={sc.id} className="border-b hover:bg-slate-50 transition-colors" style={{ borderColor:"#f1f5f9" }}>
                    <td className="px-4 py-3">
                      <div className="font-semibold text-sm text-slate-700">{sc.title}</div>
                      <span className="text-xs font-semibold px-2 py-0.5 rounded-full mt-0.5 inline-block" style={{ background:cat.bg, color:cat.color }}>{cat.label}</span>
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-600">{sc.provider}</td>
                    <td className="px-4 py-3">
                      <span className="text-sm font-bold" style={{ color:"#16a34a" }}>{sc.amount}</span>
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-500">
                      {new Date(sc.deadline) < new Date() ?
                        <span className="text-xs font-semibold" style={{ color:"#dc2626" }}>⚠️ Đã hết hạn</span> :
                        new Date(sc.deadline).toLocaleDateString("vi-VN")
                      }
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-sm font-bold text-slate-700">≥ {sc.gpa_required}</span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-sm font-semibold" style={{ color:"#0891b2" }}>{sc.applicants}</span>
                      <span className="text-xs text-slate-400 ml-1">đơn</span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-xs font-semibold px-2.5 py-1 rounded-full" style={{ background:st.bg, color:st.color }}>{st.label}</span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-1">
                        <button className="w-7 h-7 rounded-lg flex items-center justify-center hover:bg-blue-50 transition-all" style={{ color:"#3b82f6" }}><FontAwesomeIcon icon={faEye} className="text-xs"/></button>
                        <button className="w-7 h-7 rounded-lg flex items-center justify-center hover:bg-amber-50 transition-all" style={{ color:"#f59e0b" }}><FontAwesomeIcon icon={faPencil} className="text-xs"/></button>
                        <button className="w-7 h-7 rounded-lg flex items-center justify-center hover:bg-red-50 transition-all" style={{ color:"#dc2626" }}><FontAwesomeIcon icon={faTrash} className="text-xs"/></button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      {showModal && <EventModal onClose={() => setShowModal(false)}/>}
    </div>
  );
};

export default EventsManagement;
