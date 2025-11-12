import React, { useState, useEffect } from 'react';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';
import apiClient from '../lib/axios';

interface ModelMetrics {
  model_id: string;
  model_name: string;
  request_count: number;
  avg_latency_ms: number;
  error_rate: number;
  requests_per_minute: number;
}

interface LatencyDataPoint {
  timestamp: string;
  latency: number;
  model_name: string;
}

const Monitoring: React.FC = () => {
  const [timeRange, setTimeRange] = useState<'hour' | 'day' | 'week'>('hour');
  const [modelMetrics, setModelMetrics] = useState<ModelMetrics[]>([]);
  const [latencyData, setLatencyData] = useState<LatencyDataPoint[]>([]);
  const [systemMetrics, setSystemMetrics] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    fetchMetrics();
    const interval = setInterval(fetchMetrics, 10000); // Refresh every 10 seconds
    return () => clearInterval(interval);
  }, [timeRange]);

  const fetchMetrics = async () => {
    setIsLoading(true);
    setError('');

    try {
      const now = new Date();
      let startTime: Date;

      switch (timeRange) {
        case 'hour':
          startTime = new Date(now.getTime() - 60 * 60 * 1000);
          break;
        case 'day':
          startTime = new Date(now.getTime() - 24 * 60 * 60 * 1000);
          break;
        case 'week':
          startTime = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
          break;
      }

      // Fetch system metrics
      const systemResponse = await apiClient.get('/api/metrics/system', {
        params: {
          start_time: startTime.toISOString(),
          end_time: now.toISOString()
        }
      });
      setSystemMetrics(systemResponse.data);

      // Fetch per-model metrics
      const modelsResponse = await apiClient.get('/api/models');
      const models = modelsResponse.data.models || [];

      const metricsPromises = models.map(async (model: any) => {
        try {
          const response = await apiClient.get(`/api/metrics/models/${model.id}`, {
            params: {
              start_time: startTime.toISOString(),
              end_time: now.toISOString()
            }
          });
          return {
            model_id: model.id,
            model_name: model.name,
            ...response.data
          };
        } catch {
          return null;
        }
      });

      const metrics = (await Promise.all(metricsPromises)).filter(m => m !== null);
      setModelMetrics(metrics as ModelMetrics[]);

      // Fetch latency time series data
      const logsResponse = await apiClient.get('/api/logs', {
        params: {
          start_time: startTime.toISOString(),
          end_time: now.toISOString(),
          limit: 100
        }
      });

      const logs = logsResponse.data.logs || [];
      const latencyPoints = logs
        .filter((log: any) => log.latency_ms)
        .map((log: any) => ({
          timestamp: new Date(log.timestamp).toLocaleTimeString(),
          latency: log.latency_ms,
          model_name: log.model_name || 'Unknown'
        }));
      setLatencyData(latencyPoints);
    } catch (err: any) {
      setError(err.response?.data?.error?.message || 'Failed to fetch metrics');
    } finally {
      setIsLoading(false);
    }
  };

  const formatErrorRate = (rate: number) => {
    return (rate * 100).toFixed(2) + '%';
  };

  return (
    <div>
      <div className="mb-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-2xl font-bold text-gray-900">Monitoring Dashboard</h2>
          <div className="flex gap-2">
            <button
              onClick={() => setTimeRange('hour')}
              className={`px-4 py-2 rounded-md ${
                timeRange === 'hour'
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
              }`}
            >
              Last Hour
            </button>
            <button
              onClick={() => setTimeRange('day')}
              className={`px-4 py-2 rounded-md ${
                timeRange === 'day'
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
              }`}
            >
              Last Day
            </button>
            <button
              onClick={() => setTimeRange('week')}
              className={`px-4 py-2 rounded-md ${
                timeRange === 'week'
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
              }`}
            >
              Last Week
            </button>
          </div>
        </div>
        <p className="text-sm text-gray-600">Auto-refreshes every 10 seconds</p>
      </div>

      {error && (
        <div className="mb-4 p-4 bg-red-100 border border-red-400 text-red-700 rounded">
          {error}
        </div>
      )}

      {isLoading && !systemMetrics ? (
        <div className="flex justify-center items-center py-12">
          <div className="text-gray-600">Loading metrics...</div>
        </div>
      ) : (
        <div className="space-y-6">
          {/* System Overview Cards */}
          {systemMetrics && (
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="bg-white rounded-lg shadow-md p-6">
                <h3 className="text-sm font-medium text-gray-600 mb-2">Total Requests</h3>
                <p className="text-3xl font-bold text-gray-900">
                  {systemMetrics.total_requests || 0}
                </p>
              </div>
              <div className="bg-white rounded-lg shadow-md p-6">
                <h3 className="text-sm font-medium text-gray-600 mb-2">Avg Latency</h3>
                <p className="text-3xl font-bold text-gray-900">
                  {systemMetrics.avg_latency_ms?.toFixed(0) || 0} ms
                </p>
              </div>
              <div className="bg-white rounded-lg shadow-md p-6">
                <h3 className="text-sm font-medium text-gray-600 mb-2">Error Rate</h3>
                <p className="text-3xl font-bold text-red-600">
                  {formatErrorRate(systemMetrics.error_rate || 0)}
                </p>
              </div>
              <div className="bg-white rounded-lg shadow-md p-6">
                <h3 className="text-sm font-medium text-gray-600 mb-2">Active Models</h3>
                <p className="text-3xl font-bold text-gray-900">
                  {systemMetrics.active_models || 0}
                </p>
              </div>
            </div>
          )}

          {/* Latency Over Time Chart */}
          <div className="bg-white rounded-lg shadow-md p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Request Latency Over Time</h3>
            {latencyData.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={latencyData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="timestamp" />
                  <YAxis label={{ value: 'Latency (ms)', angle: -90, position: 'insideLeft' }} />
                  <Tooltip />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey="latency"
                    stroke="#3b82f6"
                    strokeWidth={2}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-gray-600 text-center py-12">No latency data available</p>
            )}
          </div>

          {/* Request Count Per Model Chart */}
          <div className="bg-white rounded-lg shadow-md p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Request Count by Model</h3>
            {modelMetrics.length > 0 ? (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={modelMetrics}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="model_name" />
                  <YAxis label={{ value: 'Requests', angle: -90, position: 'insideLeft' }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="request_count" fill="#3b82f6" />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-gray-600 text-center py-12">No model metrics available</p>
            )}
          </div>

          {/* Model Metrics Table */}
          <div className="bg-white rounded-lg shadow-md p-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Model Performance</h3>
            {modelMetrics.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Model Name
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Requests
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Avg Latency
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Error Rate
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Req/Min
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {modelMetrics.map((metric) => (
                      <tr key={metric.model_id}>
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                          {metric.model_name}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                          {metric.request_count}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                          {metric.avg_latency_ms?.toFixed(0)} ms
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm">
                          <span className={metric.error_rate > 0.05 ? 'text-red-600' : 'text-gray-600'}>
                            {formatErrorRate(metric.error_rate)}
                          </span>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                          {metric.requests_per_minute?.toFixed(2)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-gray-600 text-center py-12">No model metrics available</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default Monitoring;
