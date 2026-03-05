import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import logohvnh from "../assets/logohvnh.png";

const Login: React.FC = () => {
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const navigate = useNavigate();

    const handleLogin = (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setLoading(true);

        // Simulate a small delay
        setTimeout(() => {
            const trimmedEmail = email.trim().toLowerCase();

            // Admin login
            if (trimmedEmail === "admin" || trimmedEmail === "admin@hvnh.edu.vn") {
                localStorage.setItem("auth_role", "admin");
                localStorage.setItem("auth_email", trimmedEmail);
                navigate("/admin");
                return;
            }

            // User login – must end with @hvnh.edu.vn
            if (trimmedEmail.endsWith("@hvnh.edu.vn")) {
                localStorage.setItem("auth_role", "user");
                localStorage.setItem("auth_email", trimmedEmail);
                navigate("/");
                return;
            }

            // Invalid
            setError("Tài khoản phải có đuôi @hvnh.edu.vn hoặc là tài khoản Admin.");
            setLoading(false);
        }, 600);
    };

    return (
        <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-[#0f172a] via-[#1e293b] to-[#0ea5e9] relative overflow-hidden">
            {/* Background decorations */}
            <div className="absolute top-[-120px] left-[-120px] w-[400px] h-[400px] bg-cyan-500/20 rounded-full blur-3xl animate-pulse" />
            <div className="absolute bottom-[-100px] right-[-100px] w-[350px] h-[350px] bg-blue-600/20 rounded-full blur-3xl animate-pulse" />
            <div className="absolute top-[40%] left-[60%] w-[200px] h-[200px] bg-purple-500/10 rounded-full blur-2xl" />

            <div className="relative z-10 w-full max-w-md mx-4">
                {/* Glass card */}
                <div className="backdrop-blur-xl bg-white/10 border border-white/20 rounded-3xl shadow-2xl p-8 md:p-10">
                    {/* Logo / Title */}
                    <div className="text-center mb-8">
                        <img src={logohvnh} alt="HVNH Logo" className="w-20 h-20 object-contain mb-4 mx-auto" />
                        <h1 className="text-2xl font-bold text-white tracking-tight">Banking Academy AI Assistant</h1>
                        <p className="text-slate-300 text-sm mt-1">Đăng nhập để tiếp tục</p>
                    </div>

                    {/* Error */}
                    {error && (
                        <div className="mb-5 flex items-start gap-2 bg-red-500/20 border border-red-400/30 text-red-200 rounded-xl px-4 py-3 text-sm animate-shake">
                            <svg xmlns="http://www.w3.org/2000/svg" className="w-5 h-5 mt-0.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                                <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                            </svg>
                            <span>{error}</span>
                        </div>
                    )}

                    {/* Form */}
                    <form onSubmit={handleLogin} className="space-y-5">
                        {/* Email */}
                        <div>
                            <label htmlFor="login-email" className="block text-sm font-medium text-slate-300 mb-1.5">
                                Email / Tài khoản
                            </label>
                            <div className="relative">
                                <span className="absolute inset-y-0 left-0 flex items-center pl-3.5 text-slate-400">
                                    <svg xmlns="http://www.w3.org/2000/svg" className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                                        <path strokeLinecap="round" strokeLinejoin="round" d="M16 12a4 4 0 10-8 0 4 4 0 008 0zm0 0v1.5a2.5 2.5 0 005 0V12a9 9 0 10-9 9m4.5-1.206a8.959 8.959 0 01-4.5 1.207" />
                                    </svg>
                                </span>
                                <input
                                    id="login-email"
                                    type="text"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    className="w-full pl-11 pr-4 py-3 bg-white/10 border border-white/20 rounded-xl text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-cyan-400/60 focus:border-transparent transition-all duration-200"
                                    placeholder="admin hoặc sinhvien@hvnh.edu.vn"
                                    required
                                    autoFocus
                                />
                            </div>
                        </div>

                        {/* Password */}
                        <div>
                            <label htmlFor="login-password" className="block text-sm font-medium text-slate-300 mb-1.5">
                                Mật khẩu
                            </label>
                            <div className="relative">
                                <span className="absolute inset-y-0 left-0 flex items-center pl-3.5 text-slate-400">
                                    <svg xmlns="http://www.w3.org/2000/svg" className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                                        <path strokeLinecap="round" strokeLinejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                                    </svg>
                                </span>
                                <input
                                    id="login-password"
                                    type="password"
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                    className="w-full pl-11 pr-4 py-3 bg-white/10 border border-white/20 rounded-xl text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-cyan-400/60 focus:border-transparent transition-all duration-200"
                                    placeholder="Nhập mật khẩu"
                                    required
                                />
                            </div>
                        </div>

                        {/* Submit */}
                        <button
                            id="login-submit"
                            type="submit"
                            disabled={loading}
                            className="w-full py-3 rounded-xl font-semibold text-white bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 shadow-lg shadow-cyan-500/25 hover:shadow-cyan-500/40 transition-all duration-300 disabled:opacity-60 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                        >
                            {loading ? (
                                <>
                                    <svg className="animate-spin h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                                    </svg>
                                    Đang đăng nhập...
                                </>
                            ) : (
                                "Đăng nhập"
                            )}
                        </button>
                    </form>

                    {/* Footer */}
                    <p className="text-center text-xs text-slate-400 mt-6">
                        © 2026 HVNH &middot; Học viện Ngân hàng
                    </p>
                </div>
            </div>
        </div>
    );
};

export default Login;
