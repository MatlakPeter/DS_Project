import React, { useState, useEffect, useCallback } from 'react';
import { apiFetch } from './api';
import ConsumptionChart from './ConsumptionChart';

function getTodayUtcDate() {
    return new Date().toISOString().slice(0, 10);
}

function ClientDashboard() {
    const [devices, setDevices] = useState([]);
    const [selectedDeviceId, setSelectedDeviceId] = useState('');
    const [selectedDate, setSelectedDate] = useState(getTodayUtcDate());
    const [chartType, setChartType] = useState('bar'); // 'bar' | 'line'
    const [hourlyData, setHourlyData] = useState([]);
    const [loadingChart, setLoadingChart] = useState(false);
    const [error, setError] = useState(null);
    const [chartError, setChartError] = useState(null);

    useEffect(() => {
        loadMyDevices();
    }, []);

    const loadMyDevices = async () => {
        try {
            setError(null);
            const data = await apiFetch('/api/devices/my');
            setDevices(data);
            if (data.length > 0) {
                setSelectedDeviceId((prev) => prev || data[0].id);
            }
        } catch (err) {
            setError(err.message);
        }
    };

    const loadConsumption = useCallback(async (deviceId, dateStr) => {
        if (!deviceId || !dateStr) return;
        setLoadingChart(true);
        setChartError(null);
        try {
            const url = `/api/monitoring/consumption?device_id=${encodeURIComponent(deviceId)}&date=${encodeURIComponent(dateStr)}`;
            const data = await apiFetch(url);
            setHourlyData(data.hourly_consumption || []);
        } catch (err) {
            setChartError(err.message);
            setHourlyData([]);
        } finally {
            setLoadingChart(false);
        }
    }, []);

    useEffect(() => {
        if (selectedDeviceId && selectedDate) {
            loadConsumption(selectedDeviceId, selectedDate);
        }
    }, [selectedDeviceId, selectedDate, loadConsumption]);

    const selectedDevice = devices.find((d) => d.id === selectedDeviceId) || null;
    const totalDailyKwh = hourlyData.reduce((sum, pt) => sum + (pt.energy_kwh || 0), 0);
    const peakPoint = hourlyData.reduce(
        (best, pt) => (pt.energy_kwh > best.energy_kwh ? pt : best),
        { hour: 0, energy_kwh: 0 }
    );

    return (
        <div style={{ padding: '20px', maxWidth: '1100px', margin: '0 auto' }}>
            <h2>My Energy Meters</h2>
            {error && <div style={{ color: 'red', marginBottom: '10px' }}>{error}</div>}

            <table border="1" cellPadding="10" style={{ borderCollapse: 'collapse', width: '100%' }}>
                <thead>
                    <tr>
                        <th>Device Name</th>
                        <th>Address</th>
                        <th>Max Consumption (kWh)</th>
                        <th>Description</th>
                        <th>History</th>
                    </tr>
                </thead>
                <tbody>
                    {devices.length === 0 ? (
                        <tr><td colSpan="5">No devices assigned to you yet.</td></tr>
                    ) : (
                        devices.map((dev) => {
                            const isSelected = dev.id === selectedDeviceId;
                            return (
                                <tr
                                    key={dev.id}
                                    style={{ backgroundColor: isSelected ? '#eff6ff' : 'transparent' }}
                                >
                                    <td><strong>{dev.name}</strong></td>
                                    <td>{dev.address || 'N/A'}</td>
                                    <td>{dev.max_consumption}</td>
                                    <td>{dev.description || 'N/A'}</td>
                                    <td>
                                        <button onClick={() => setSelectedDeviceId(dev.id)}>
                                            {isSelected ? 'Viewing' : 'View Chart'}
                                        </button>
                                    </td>
                                </tr>
                            );
                        })
                    )}
                </tbody>
            </table>

            {devices.length > 0 && (
                <div style={{ marginTop: '30px', padding: '20px', border: '1px solid #ddd', borderRadius: '8px' }}>
                    <h3 style={{ marginTop: 0 }}>Historical Energy Consumption</h3>

                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '15px', alignItems: 'center' }}>
                        <label>
                            <strong>Device: </strong>
                            <select
                                value={selectedDeviceId}
                                onChange={(e) => setSelectedDeviceId(e.target.value)}
                            >
                                {devices.map((dev) => (
                                    <option key={dev.id} value={dev.id}>
                                        {dev.name}
                                    </option>
                                ))}
                            </select>
                        </label>

                        <label>
                            <strong>Day: </strong>
                            <input
                                type="date"
                                value={selectedDate}
                                onChange={(e) => setSelectedDate(e.target.value)}
                            />
                        </label>

                        <div>
                            <strong>Chart Type: </strong>
                            <button
                                onClick={() => setChartType('bar')}
                                style={{
                                    marginRight: '6px',
                                    fontWeight: chartType === 'bar' ? 'bold' : 'normal',
                                    backgroundColor: chartType === 'bar' ? '#2563eb' : '#f3f4f6',
                                    color: chartType === 'bar' ? '#fff' : '#000',
                                    border: '1px solid #ccc',
                                    padding: '5px 10px',
                                    cursor: 'pointer',
                                }}
                            >
                                Bar Chart
                            </button>
                            <button
                                onClick={() => setChartType('line')}
                                style={{
                                    fontWeight: chartType === 'line' ? 'bold' : 'normal',
                                    backgroundColor: chartType === 'line' ? '#2563eb' : '#f3f4f6',
                                    color: chartType === 'line' ? '#fff' : '#000',
                                    border: '1px solid #ccc',
                                    padding: '5px 10px',
                                    cursor: 'pointer',
                                }}
                            >
                                Line Chart
                            </button>
                        </div>

                        <button
                            onClick={() => loadConsumption(selectedDeviceId, selectedDate)}
                            disabled={loadingChart}
                            style={{ padding: '5px 10px', cursor: 'pointer' }}
                        >
                            {loadingChart ? 'Loading...' : 'Refresh'}
                        </button>
                    </div>

                    {chartError && (
                        <div style={{ color: 'red', marginTop: '12px' }}>
                            Error loading consumption: {chartError}
                        </div>
                    )}

                    {!chartError && selectedDevice && (
                        <>
                            <div style={{ display: 'flex', gap: '24px', marginTop: '14px', fontSize: '14px', color: '#333' }}>
                                <span>
                                    <strong>Daily Total:</strong> {totalDailyKwh.toFixed(3)} kWh
                                </span>
                                <span>
                                    <strong>Peak Hour:</strong>{' '}
                                    {peakPoint.energy_kwh > 0
                                        ? `${String(peakPoint.hour).padStart(2, '0')}:00 (${peakPoint.energy_kwh.toFixed(3)} kWh)`
                                        : 'No readings yet'}
                                </span>
                            </div>

                            {totalDailyKwh === 0 && !loadingChart && (
                                <p style={{ color: '#666', fontStyle: 'italic', marginTop: '10px' }}>
                                    No measurements recorded for this device on {selectedDate}.
                                </p>
                            )}

                            <ConsumptionChart
                                hourlyData={hourlyData}
                                chartType={chartType}
                                deviceName={selectedDevice.name}
                                selectedDate={selectedDate}
                                maxConsumption={selectedDevice.max_consumption}
                            />
                        </>
                    )}
                </div>
            )}
        </div>
    );
}

export default ClientDashboard;
