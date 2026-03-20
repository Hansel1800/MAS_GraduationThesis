import React, { useState, useEffect, useCallback, useRef } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faUsers, faUserGraduate, faUserShield, faCheckCircle,
  faPlus, faArrowTrendUp,
} from "@fortawesome/free-solid-svg-icons";

// Types
import { User, UserFilters as IUserFilters } from "../types/user";
import adminApi from "../apis/adminApi";

// Sub-components — absolute path to avoid TS module resolution cache
import UserFilterBar from "../admincomponents/UserFilters";
import UserDataTable from "../admincomponents/UserTable";
import UserEditDrawer from "../admincomponents/UserDrawer";
import UserDeleteModal from "../admincomponents/DeleteConfirmModal";
import UserCreateModal from "../admincomponents/CreateUserModal";

// ── Stat Card ────────────────────────────────────────────────────────────────
interface StatCardProps {
  icon: any; label: string; value: string | number;
  delta?: string; iconBg: string; iconColor: string;
}
const StatCard: React.FC<StatCardProps> = ({ icon, label, value, delta, iconBg, iconColor }) => (
  <div
    className="bg-white rounded-2xl p-5 flex items-center gap-4 shadow-sm"
    style={{ border: "1px solid #e2e8f0" }}
  >
    <div
      className="w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0"
      style={{ background: iconBg }}
    >
      <FontAwesomeIcon icon={icon} style={{ color: iconColor, fontSize: "1.1rem" }} />
    </div>
    <div className="min-w-0">
      <div className="text-xs text-slate-500 font-medium uppercase tracking-wider truncate">{label}</div>
      <div className="text-2xl font-bold text-slate-800 leading-tight">
        {typeof value === "number" ? value.toLocaleString("vi-VN") : value}
      </div>
      {delta && (
        <div className="flex items-center gap-1 mt-0.5">
          <FontAwesomeIcon icon={faArrowTrendUp} style={{ color: "#16a34a", fontSize: "0.65rem" }} />
          <span className="text-xs font-semibold" style={{ color: "#16a34a" }}>{delta}</span>
        </div>
      )}
    </div>
  </div>
);

// ── Toast ─────────────────────────────────────────────────────────────────────
export interface ToastMsg { id: number; type: "success" | "error"; text: string; }

const Toast: React.FC<{ toasts: ToastMsg[]; onDismiss: (id: number) => void }> = ({ toasts, onDismiss }) => (
  <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-2">
    {toasts.map((t) => (
      <div
        key={t.id}
        className="flex items-center gap-3 px-4 py-3 rounded-xl shadow-lg text-white text-sm font-medium cursor-pointer"
        style={{ background: t.type === "success" ? "#16a34a" : "#dc2626", minWidth: 260 }}
        onClick={() => onDismiss(t.id)}
      >
        <span>{t.type === "success" ? "✅" : "❌"}</span>
        <span>{t.text}</span>
      </div>
    ))}
  </div>
);

// ── Main Component ────────────────────────────────────────────────────────────
const UserManagement: React.FC = () => {
  const [filters, setFilters] = useState<IUserFilters>({
    search: "", role: "all", is_active: null, major_code: "", page: 1, page_size: 20,
  });
  const [users, setUsers] = useState<User[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);

  const [drawerUser, setDrawerUser] = useState<User | null>(null);
  const [drawerMode, setDrawerMode] = useState<"view" | "edit">("view");
  const [deleteTarget, setDeleteTarget] = useState<User | null>(null);
  const [showCreateModal, setShowCreateModal] = useState(false);

  const [toasts, setToasts] = useState<ToastMsg[]>([]);
  const toastCounter = useRef(0);
  const searchTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const addToast = (type: "success" | "error", text: string) => {
    const id = ++toastCounter.current;
    setToasts((prev) => [...prev, { id, type, text }]);
    setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), 3500);
  };

  const handleSearchChange = (val: string) => {
    if (searchTimer.current) clearTimeout(searchTimer.current);
    searchTimer.current = setTimeout(() => {
      setFilters((f) => ({ ...f, search: val, page: 1 }));
    }, 300);
  };

  const fetchUsers = useCallback(async () => {
    setLoading(true);
    try {
      const res = await adminApi.getUsers(filters);
      setUsers(res.items);
      setTotal(res.total);
    } catch (err: any) {
      addToast("error", `Lỗi tải danh sách: ${err.message}`);
    } finally {
      setLoading(false);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filters]);

  useEffect(() => { fetchUsers(); }, [fetchUsers]);

  const totalUsers = total;
  const students = users.filter((u) => u.role === "student").length;
  const admins = users.filter((u) => u.role === "admin").length;
  const active = users.filter((u) => u.is_active).length;
  const totalPages = Math.ceil(total / filters.page_size);

  const handleSaveUser = async (id: string, data: any) => {
    try {
      await adminApi.updateUser(id, data);
      addToast("success", "Cập nhật người dùng thành công!");
      setDrawerUser(null);
      fetchUsers();
    } catch (err: any) {
      addToast("error", `Lỗi cập nhật: ${err.message}`);
    }
  };

  const handleDeleteUser = async (user: User) => {
    try {
      await adminApi.deleteUser(user.id);
      addToast("success", `Đã xóa người dùng ${user.full_name}`);
      setDeleteTarget(null);
      fetchUsers();
    } catch (err: any) {
      addToast("error", `Lỗi xóa: ${err.message}`);
    }
  };

  const handleCreateUser = async (data: any) => {
    try {
      await adminApi.createUser(data);
      addToast("success", "Tạo người dùng thành công!");
      setShowCreateModal(false);
      fetchUsers();
    } catch (err: any) {
      addToast("error", `Lỗi tạo: ${err.message}`);
    }
  };

  return (
    <div className="p-6 min-h-screen" style={{ background: "#f0f2f5" }}>
      {/* ── Page Header ── */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div
            className="w-10 h-10 rounded-xl flex items-center justify-center"
            style={{ background: "linear-gradient(135deg,#0891b2,#7c3aed)" }}
          >
            <FontAwesomeIcon icon={faUsers} className="text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-800">Quản lý Người dùng</h1>
            <p className="text-xs text-slate-500">Quản lý tài khoản sinh viên, admin và nhân viên</p>
          </div>
        </div>
        <button
          onClick={() => setShowCreateModal(true)}
          className="flex items-center gap-2 px-4 py-2.5 rounded-xl text-white text-sm font-semibold shadow-sm transition-all hover:opacity-90 active:scale-95"
          style={{ background: "linear-gradient(135deg,#0891b2,#0284c7)" }}
        >
          <FontAwesomeIcon icon={faPlus} />
          Thêm người dùng
        </button>
      </div>

      {/* ── Stat Cards ── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard icon={faUsers}        label="Tổng người dùng" value={totalUsers} delta="+100 tuần này" iconBg="#eff6ff" iconColor="#3b82f6" />
        <StatCard icon={faUserGraduate} label="Sinh viên"       value={students}                        iconBg="#f0fdf4" iconColor="#16a34a" />
        <StatCard icon={faUserShield}   label="Admin"           value={admins}                          iconBg="#faf5ff" iconColor="#7c3aed" />
        <StatCard icon={faCheckCircle}  label="Active"          value={active}   delta="Hoạt động tốt" iconBg="#ecfdf5" iconColor="#059669" />
      </div>

      {/* ── Filters ── */}
      <UserFilterBar
        filters={filters}
        onSearchChange={handleSearchChange}
        onFilterChange={(key, val) => setFilters((f) => ({ ...f, [key]: val, page: 1 }))}
        total={total}
      />

      {/* ── Table ── */}
      <UserDataTable
        users={users}
        loading={loading}
        onView={(u) => { setDrawerUser(u); setDrawerMode("view"); }}
        onEdit={(u) => { setDrawerUser(u); setDrawerMode("edit"); }}
        onDelete={(u) => setDeleteTarget(u)}
        currentPage={filters.page}
        totalPages={totalPages}
        onPageChange={(p) => setFilters((f) => ({ ...f, page: p }))}
        total={total}
        pageSize={filters.page_size}
      />

      {/* ── Drawers & Modals ── */}
      {drawerUser && (
        <UserEditDrawer
          user={drawerUser}
          mode={drawerMode}
          onClose={() => setDrawerUser(null)}
          onSave={handleSaveUser}
          onSwitchEdit={() => setDrawerMode("edit")}
        />
      )}

      {deleteTarget && (
        <UserDeleteModal
          user={deleteTarget}
          onConfirm={() => handleDeleteUser(deleteTarget)}
          onCancel={() => setDeleteTarget(null)}
        />
      )}

      {showCreateModal && (
        <UserCreateModal
          onClose={() => setShowCreateModal(false)}
          onSave={handleCreateUser}
        />
      )}

      <Toast toasts={toasts} onDismiss={(id) => setToasts((p) => p.filter((t) => t.id !== id))} />
    </div>
  );
};

export default UserManagement;