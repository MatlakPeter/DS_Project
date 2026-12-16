import React, { useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Login from './Login';
import AdminDashboard from './AdminDashboard';
import ClientDashboard from './ClientDashboard';
import Notifications from './Notifications';

function App() {
    // Read initial auth state from localStorage
    const [auth, setAuth] = useState({
        token: localStorage.getItem("token"),
        role: localStorage.getItem("role"),
        userId: localStorage.getItem("userId")
    });

    const handleLogout = () => {
        localStorage.clear();
        setAuth({ token: null, role: null, userId: null });
    };

    return (
        <Router>
            <div>
                {/* Simple global navigation bar */}
                {auth.token && (
                    <nav style={{ padding: '10px', background: '#eee', display: 'flex', justifyContent: 'space-between' }}>
                        <strong>Energy Management System</strong>
                        <button onClick={handleLogout}>Logout</button>
                    </nav>
                )}

                {auth.token && <Notifications token={auth.token} role={auth.role} />}

                <Routes>
                    {/* Public Route */}
                    <Route 
                        path="/login" 
                        element={auth.token ? <Navigate to={auth.role === "ADMIN" ? "/admin" : "/client"} /> : <Login setAuth={setAuth} />} 
                    />

                    {/* Admin Protected Route */}
                    <Route 
                        path="/admin" 
                        element={
                            auth.token && auth.role === "ADMIN" 
                                ? <AdminDashboard /> 
                                : <Navigate to="/login" />
                        } 
                    />

                    {/* Client Protected Route */}
                    <Route 
                        path="/client" 
                        element={
                            auth.token && auth.role === "CLIENT" 
                                ? <ClientDashboard /> 
                                : <Navigate to="/login" />
                        } 
                    />

                    {/* Fallback routing */}
                    <Route 
                        path="*" 
                        element={<Navigate to={auth.token ? (auth.role === "ADMIN" ? "/admin" : "/client") : "/login"} />} 
                    />
                </Routes>
            </div>
        </Router>
    );
}

export default App;
