import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import Overview from "../admincomponents/Overview.tsx";
import UserManagement from "../admincomponents/UserManagement.tsx";
import QualityControl from "../admincomponents/QualityControl.tsx";
import SystemHealth from "../admincomponents/SystemHealth.tsx";

const MENU = [
  { key: "overview", label: "Trang tổng quan" },
  { key: "user", label: "Quản lý người dùng" },
  { key: "quality", label: "Kiểm soát chất lượng" },
  { key: "system", label: "Sức khỏe hệ thống" },
];

const AdminApp: React.FC = () => {
  const [selected, setSelected] = useState("overview");
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem("auth_role");
    localStorage.removeItem("auth_email");
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex flex-col bg-gray-50">
      {/* Header */}
      <header className="h-14 bg-cyan-100 flex items-center justify-between px-6 shadow">
        <h1 className="text-xl font-bold">BẢNG QUẢN TRỊ (ADMIN DASHBOARD)</h1>
        <button
          onClick={handleLogout}
          className="px-4 py-1.5 text-sm font-medium bg-red-500 text-white rounded-lg hover:bg-red-600 transition-colors"
        >
          Đăng xuất
        </button>
      </header>
      <div className="flex flex-1">
        {/* Sidebar */}
        <aside className="w-64 bg-white border-r border-slate-200 p-4">
          <nav>
            <ul className="space-y-2">
              {MENU.map((item) => (
                <li key={item.key}>
                  <button
                    className={`w-full text-left px-3 py-2 rounded-lg font-medium transition-colors ${selected === item.key
                        ? "bg-cyan-100 text-primary"
                        : "hover:bg-slate-100"
                      }`}
                    onClick={() => setSelected(item.key)}
                  >
                    {item.label}
                  </button>
                </li>
              ))}
            </ul>
          </nav>
        </aside>
        {/* Main content */}
        <main className="flex-1 p-8">
          {selected === "overview" && <Overview />}
          {selected === "user" && <UserManagement />}
          {selected === "quality" && <QualityControl />}
          {selected === "system" && <SystemHealth />}
        </main>
      </div>
    </div>
  );
};

export default AdminApp;