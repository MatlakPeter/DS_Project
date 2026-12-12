import React, { useState } from 'react';
import { apiFetch } from './api';
import { useNavigate } from 'react-router-dom';

function Login({ setAuth }) {
    const [isRegister, setIsRegister] = useState(false);
    const [formData, setFormData] = useState({ username: '', password: '', name: '' });
    const [error, setError] = useState(null);
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError(null);
        try {
            const endpoint = isRegister ? "/api/auth/register" : "/api/auth/login";
            // For registration, we default the role to CLIENT
            const body = isRegister ? { ...formData, role: "CLIENT" } : { username: formData.username, password: formData.password };
            
            const data = await apiFetch(endpoint, {
                method: "POST",
                body: JSON.stringify(body)
            });

            // Save credentials from auth-service
            localStorage.setItem("token", data.access_token);
            localStorage.setItem("role", data.role);
            localStorage.setItem("userId", data.user_id);
            
            setAuth({ token: data.access_token, role: data.role, userId: data.user_id });
            
            // Redirect based on role
            if (data.role === "ADMIN") {
                navigate("/admin");
            } else {
                navigate("/client");
            }
        } catch (err) {
            setError(err.message);
        }
    };

    return (
        <div style={{ padding: '20px', maxWidth: '300px', margin: '0 auto' }}>
            <h2>{isRegister ? "Register" : "Login"}</h2>
            {error && <div style={{ color: 'red', marginBottom: '10px' }}>{error}</div>}
            
            <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                {isRegister && (
                    <input 
                        type="text" 
                        placeholder="Full Name" 
                        required 
                        value={formData.name}
                        onChange={(e) => setFormData({...formData, name: e.target.value})} 
                    />
                )}
                <input 
                    type="text" 
                    placeholder="Username" 
                    required 
                    value={formData.username}
                    onChange={(e) => setFormData({...formData, username: e.target.value})} 
                />
                <input 
                    type="password" 
                    placeholder="Password" 
                    required 
                    value={formData.password}
                    onChange={(e) => setFormData({...formData, password: e.target.value})} 
                />
                <button type="submit">{isRegister ? "Sign Up" : "Sign In"}</button>
            </form>
            
            <button 
                onClick={() => setIsRegister(!isRegister)} 
                style={{ marginTop: '15px', background: 'none', border: 'none', color: 'blue', cursor: 'pointer' }}
            >
                {isRegister ? "Already have an account? Login" : "Need an account? Register"}
            </button>
        </div>
    );
}

export default Login;
