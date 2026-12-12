import React, { useEffect, useRef } from 'react';
import Chart from 'chart.js/auto';

function ConsumptionChart({ hourlyData, chartType, deviceName, selectedDate, maxConsumption }) {
    const canvasRef = useRef(null);
    const chartInstanceRef = useRef(null);

    useEffect(() => {
        if (!canvasRef.current) return;

        // Destroy any existing chart before rendering a new type or dataset
        if (chartInstanceRef.current) {
            chartInstanceRef.current.destroy();
            chartInstanceRef.current = null;
        }

        // Normalize into 24 ordered hour buckets (00:00 -> 23:00)
        const byHour = new Map(hourlyData.map((pt) => [pt.hour, pt.energy_kwh]));
        const labels = Array.from({ length: 24 }, (_, h) => `${String(h).padStart(2, '0')}:00`);
        const values = Array.from({ length: 24 }, (_, h) => byHour.get(h) ?? 0);

        const barColors = values.map((val) =>
            maxConsumption && val > maxConsumption
                ? 'rgba(220, 53, 69, 0.75)'   // Red highlight if hourly consumption exceeds limit
                : 'rgba(37, 99, 235, 0.70)'
        );

        const datasets = [
            {
                type: chartType,
                label: 'Energy Consumption (kWh)',
                data: values,
                backgroundColor: chartType === 'bar' ? barColors : 'rgba(37, 99, 235, 0.15)',
                borderColor: 'rgba(37, 99, 235, 1)',
                borderWidth: 2,
                fill: chartType === 'line',
                tension: 0.25,
                pointRadius: chartType === 'line' ? 4 : 0,
            },
        ];

        if (maxConsumption && maxConsumption > 0) {
            datasets.push({
                type: 'line',
                label: `Max Hourly Limit (${maxConsumption} kWh)`,
                data: Array(24).fill(maxConsumption),
                borderColor: 'rgba(220, 53, 69, 0.85)',
                borderWidth: 2,
                borderDash: [6, 6],
                pointRadius: 0,
                fill: false,
            });
        }

        chartInstanceRef.current = new Chart(canvasRef.current, {
            type: chartType,
            data: { labels, datasets },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    mode: 'index',
                    intersect: false,
                },
                plugins: {
                    title: {
                        display: true,
                        text: `${deviceName} — Hourly Energy Consumption (${selectedDate})`,
                        font: { size: 15 },
                    },
                    legend: {
                        display: true,
                        position: 'top',
                    },
                    tooltip: {
                        callbacks: {
                            label: (ctx) => `${ctx.dataset.label}: ${Number(ctx.parsed.y).toFixed(4)} kWh`,
                        },
                    },
                },
                scales: {
                    x: {
                        title: {
                            display: true,
                            text: 'Hour of Day (UTC)',
                        },
                    },
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: 'Energy Consumption [kWh]',
                        },
                    },
                },
            },
        });

        return () => {
            if (chartInstanceRef.current) {
                chartInstanceRef.current.destroy();
                chartInstanceRef.current = null;
            }
        };
    }, [hourlyData, chartType, deviceName, selectedDate, maxConsumption]);

    return (
        <div style={{ position: 'relative', height: '420px', width: '100%', marginTop: '15px' }}>
            <canvas ref={canvasRef} />
        </div>
    );
}

export default ConsumptionChart;
