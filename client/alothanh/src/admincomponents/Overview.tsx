import React, { useEffect, useState } from "react";

const Overview: React.FC = () => {
  const [stats, setStats] = useState({
    totalUsers: 0,
    dailyActive: 0,
    totalMessages: 0,
    usageTrends: [],
    agentDistribution: [],
  });

  useEffect(() => {
    // fetch("/api/admin/overview")
    //   .then(res => res.json())
    //   .then(data => setStats(data));
  }, []);

  return (
    <div className="bg-white rounded-lg shadow p-4">
      <h2 className="font-semibold text-lg mb-2">Trang Tổng Quan</h2>
      <div className="mb-2">
        <div className="font-medium">Chỉ Số Chính</div>
        <ul className="text-sm list-disc ml-5">
          <li>Tổng người dùng: <b>{stats.totalUsers}</b></li>
          <li>Hoạt động hằng ngày: <b>{stats.dailyActive}</b></li>
          <li>Tin nhắn đã gửi: <b>{stats.totalMessages}</b></li>
        </ul>
      </div>
      <div>
        <div className="font-medium">Biểu Đồ</div>
        <ul className="text-sm list-disc ml-5">
          <li>Xu hướng sử dụng {/* stats.usageTrends */}</li>
          <li>Phân bổ Agent {/* stats.agentDistribution */}</li>
        </ul>
      </div>
    </div>
  );
};

export default Overview;