import React, { useState, useEffect } from 'react';
import { apiFetch } from './api';

function AdminDashboard() {
    const [users, setUsers] = useState([]);
    const [devices, setDevices] = useState([]);
    const [error, setError] = useState(null);

    // Create forms
    const [newUser, setNewUser] = useState({ username: '', name: '', role: 'CLIENT', password: '' });
    const [newDevice, setNewDevice] = useState({ name: '', max_consumption: '', address: '' });

    // Edit states
    const [editUserId, setEditUserId] = useState(null);
    const [editUserForm, setEditUserForm] = useState({});
    
    const [editDeviceId, setEditDeviceId] = useState(null);
    const [editDeviceForm, setEditDeviceForm] = useState({});

    useEffect(() => {
        loadData();
    }, []);

    const loadData = async () => {
        try {
            const [usersData, devicesData] = await Promise.all([
                apiFetch("/api/users"),
                apiFetch("/api/devices")
            ]);
            setUsers(usersData);
            setDevices(devicesData);
        } catch (err) { setError(err.message); }
    };

    // --- USER CRUD ---
    const handleCreateUser = async (e) => {
        e.preventDefault();
        try {
            await apiFetch("/api/auth/register", { method: "POST", body: JSON.stringify(newUser) });
            setNewUser({ username: '', name: '', role: 'CLIENT', password: '' });
            loadData();
        } catch (err) { setError(err.message); }
    };

    const handleDeleteUser = async (id) => {
        if (!window.confirm("Delete this user? Devices will be unassigned.")) return;
        try {
            await apiFetch(`/api/users/${id}`, { method: "DELETE" });
            loadData();
        } catch (err) { setError(err.message); }
    };

    const startEditUser = (user) => {
        setEditUserId(user.id);
        setEditUserForm({ ...user });
    };

    const saveEditUser = async () => {
        try {
            await apiFetch(`/api/users/${editUserId}`, {
                method: "PUT",
                body: JSON.stringify(editUserForm)
            });
            setEditUserId(null);
            loadData();
        } catch (err) { setError(err.message); }
    };

    // --- DEVICE CRUD ---
    const handleCreateDevice = async (e) => {
        e.preventDefault();
        try {
            await apiFetch("/api/devices", { 
                method: "POST", 
                body: JSON.stringify({ ...newDevice, max_consumption: parseFloat(newDevice.max_consumption) }) 
            });
            setNewDevice({ name: '', max_consumption: '', address: '' });
            loadData();
        } catch (err) { setError(err.message); }
    };

    const handleDeleteDevice = async (id) => {
        if (!window.confirm("Delete this device?")) return;
        try {
            await apiFetch(`/api/devices/${id}`, { method: "DELETE" });
            loadData();
        } catch (err) { setError(err.message); }
    };

    const handleAssignDevice = async (deviceId, userId) => {
        try {
            if (userId === "") {
                await apiFetch(`/api/devices/${deviceId}/unassign`, { method: "PUT" });
            } else {
                await apiFetch(`/api/devices/${deviceId}/assign`, { 
                    method: "PUT", 
                    body: JSON.stringify({ user_id: userId }) 
                });
            }
            loadData();
        } catch (err) { setError(err.message); }
    };

    const startEditDevice = (device) => {
        setEditDeviceId(device.id);
        setEditDeviceForm({ ...device });
    };

    const saveEditDevice = async () => {
        try {
            // 1. Save general fields (name, address, max_consumption)
            await apiFetch(`/api/devices/${editDeviceId}`, {
                method: "PUT",
                body: JSON.stringify({
                    name: editDeviceForm.name,
                    address: editDeviceForm.address,
                    max_consumption: parseFloat(editDeviceForm.max_consumption)
                })
            });

            // 2. Check if the user assignment was changed during edit
            const originalDevice = devices.find(d => d.id === editDeviceId);
            const originalUserId = originalDevice.user_id || "";
            const newUserId = editDeviceForm.user_id || "";

            if (originalUserId !== newUserId) {
                if (newUserId === "") {
                    await apiFetch(`/api/devices/${editDeviceId}/unassign`, { method: "PUT" });
                } else {
                    await apiFetch(`/api/devices/${editDeviceId}/assign`, { 
                        method: "PUT", 
                        body: JSON.stringify({ user_id: newUserId }) 
                    });
                }
            }

            setEditDeviceId(null);
            loadData();
        } catch (err) { setError(err.message); }
    };

    return (
        <div style={{ padding: '20px' }}>
            <h2>Admin Dashboard</h2>
            {error && <div style={{ color: 'red', marginBottom: '10px' }}>{error}</div>}

            <hr />
            
            {/* --- USERS SECTION --- */}
            <h3>Users Management</h3>
            <form onSubmit={handleCreateUser} style={{ marginBottom: '15px' }}>
                <input placeholder="Username" required value={newUser.username} onChange={e => setNewUser({...newUser, username: e.target.value})} />
                <input placeholder="Password" required value={newUser.password} onChange={e => setNewUser({...newUser, password: e.target.value})} />
                <input placeholder="Full Name" required value={newUser.name} onChange={e => setNewUser({...newUser, name: e.target.value})} />
                <select value={newUser.role} onChange={e => setNewUser({...newUser, role: e.target.value})}>
                    <option value="CLIENT">CLIENT</option>
                    <option value="ADMIN">ADMIN</option>
                </select>
                <button type="submit">Create User</button>
            </form>

            <table border="1" cellPadding="5" style={{ borderCollapse: 'collapse', width: '100%', marginBottom: '30px' }}>
                <thead><tr><th>ID</th><th>Username</th><th>Name</th><th>Role</th><th>Actions</th></tr></thead>
                <tbody>
                    {users.map(u => (
                        <tr key={u.id}>
                            <td>{u.id.substring(0,8)}...</td>
                            {editUserId === u.id ? (
                                <>
                                    <td><input value={editUserForm.username} onChange={e => setEditUserForm({...editUserForm, username: e.target.value})} /></td>
                                    <td><input value={editUserForm.name} onChange={e => setEditUserForm({...editUserForm, name: e.target.value})} /></td>
                                    <td>
                                        <select value={editUserForm.role} onChange={e => setEditUserForm({...editUserForm, role: e.target.value})}>
                                            <option value="CLIENT">CLIENT</option>
                                            <option value="ADMIN">ADMIN</option>
                                        </select>
                                    </td>
                                    <td>
                                        <button onClick={saveEditUser}>Save</button>
                                        <button onClick={() => setEditUserId(null)}>Cancel</button>
                                    </td>
                                </>
                            ) : (
                                <>
                                    <td>{u.username}</td>
                                    <td>{u.name}</td>
                                    <td>{u.role}</td>
                                    <td>
                                        <button onClick={() => startEditUser(u)}>Edit</button>
                                        <button onClick={() => handleDeleteUser(u.id)}>Delete</button>
                                    </td>
                                </>
                            )}
                        </tr>
                    ))}
                </tbody>
            </table>

            <hr />

            {/* --- DEVICES SECTION --- */}
            <h3>Devices Management</h3>
            <form onSubmit={handleCreateDevice} style={{ marginBottom: '15px' }}>
                <input placeholder="Device Name" required value={newDevice.name} onChange={e => setNewDevice({...newDevice, name: e.target.value})} />
                <input placeholder="Address" value={newDevice.address} onChange={e => setNewDevice({...newDevice, address: e.target.value})} />
                <input type="number" step="0.1" placeholder="Max Consumption" required value={newDevice.max_consumption} onChange={e => setNewDevice({...newDevice, max_consumption: e.target.value})} />
                <button type="submit">Create Device</button>
            </form>

            <table border="1" cellPadding="5" style={{ borderCollapse: 'collapse', width: '100%' }}>
                <thead><tr><th>Name</th><th>Address</th><th>Max (kWh)</th><th>Assigned User</th><th>Actions</th></tr></thead>
                <tbody>
                    {devices.map(d => (
                        <tr key={d.id}>
                            {editDeviceId === d.id ? (
                                <>
                                    <td><input value={editDeviceForm.name} onChange={e => setEditDeviceForm({...editDeviceForm, name: e.target.value})} /></td>
                                    <td><input value={editDeviceForm.address || ''} onChange={e => setEditDeviceForm({...editDeviceForm, address: e.target.value})} /></td>
                                    <td><input type="number" step="0.1" value={editDeviceForm.max_consumption} onChange={e => setEditDeviceForm({...editDeviceForm, max_consumption: e.target.value})} /></td>
                                    <td>
                                        <select 
                                            value={editDeviceForm.user_id || ""} 
                                            onChange={(e) => setEditDeviceForm({...editDeviceForm, user_id: e.target.value})}
                                        >
                                            <option value="">-- Unassigned --</option>
                                            {users.filter(u => u.role === "CLIENT").map(u => (
                                                <option key={u.id} value={u.id}>{u.username}</option>
                                            ))}
                                        </select>
                                    </td>
                                    <td>
                                        <button onClick={saveEditDevice}>Save</button>
                                        <button onClick={() => setEditDeviceId(null)}>Cancel</button>
                                    </td>
                                </>
                            ) : (
                                <>
                                    <td>{d.name}</td>
                                    <td>{d.address || 'N/A'}</td>
                                    <td>{d.max_consumption}</td>
                                    <td>
                                        <select 
                                            value={d.user_id || ""} 
                                            onChange={(e) => handleAssignDevice(d.id, e.target.value)}
                                        >
                                            <option value="">-- Unassigned --</option>
                                            {users.filter(u => u.role === "CLIENT").map(u => (
                                                <option key={u.id} value={u.id}>{u.username}</option>
                                            ))}
                                        </select>
                                    </td>
                                    <td>
                                        <button onClick={() => startEditDevice(d)}>Edit</button>
                                        <button onClick={() => handleDeleteDevice(d.id)}>Delete</button>
                                    </td>
                                </>
                            )}
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
}

export default AdminDashboard;
