import React from "react";
import { Navigate } from "react-router-dom";

interface ProtectedRouteProps {
    children: React.ReactNode;
    allowedRole: "admin" | "user";
}

const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ children, allowedRole }) => {
    const role = localStorage.getItem("auth_role");

    // Not logged in at all
    if (!role) {
        return <Navigate to="/login" replace />;
    }

    // Logged in but wrong role
    if (role !== allowedRole) {
        // Redirect admin trying to access user page back to /admin and vice-versa
        if (role === "admin") {
            return <Navigate to="/admin" replace />;
        }
        return <Navigate to="/" replace />;
    }

    return <>{children}</>;
};

export default ProtectedRoute;
