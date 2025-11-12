import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import apiClient from '../lib/axios';
import ConfirmDialog from '../components/ConfirmDialog';
import { useAuth } from '../contexts/AuthContext';

interface ModelVersion {
  id: string;
  version: string;
  size_bytes: number;
  is_active: boolean;
  is_default: boolean;
  metrics: Record<string, any>;
  created_at: string;
}

interface Model {
  id: string;
  name: string;
  framework: string;
  description: string;
  created_at: string;
  versions: ModelVersion[];
}

const ModelDetail: React.FC = () => {
  const { modelId } = useParams<{ modelId: string }>();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [model, setModel] = useState<Model | null>(null);
  const [selectedVersion, setSelectedVersion] = useState<string>('');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  const [testInput, setTestInput] = useState('{}');
  const [testResult, setTestResult] = useState<any>(null);
  const [isTesting, setIsTesting] = useState(false);
  const [testError, setTestError] = useState('');
  const [isDeleteDialogOpen, setIsDeleteDialogOpen] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [versionActionLoading, setVersionActionLoading] = useState<string | null>(null);

  useEffect(() => {
    fetchModelDetails();
  }, [modelId]);

  const fetchModelDetails = async () => {
    setIsLoading(true);
    setError('');
    
    try {
      const response = await apiClient.get(`/api/models/${modelId}`);
      setModel(response.data);
      
      if (response.data.versions && response.data.versions.length > 0) {
        const defaultVersion = response.data.versions.find((v: ModelVersion) => v.is_default);
        setSelectedVersion(defaultVersion?.version || response.data.versions[0].version);
      }
    } catch (err: any) {
      setError(err.response?.data?.error?.message || 'Failed to fetch model details');
    } finally {
      setIsLoading(false);
    }
  };

  const handleTestPrediction = async () => {
    if (!model) return;
    
    setIsTesting(true);
    setTestError('');
    setTestResult(null);

    try {
      const inputData = JSON.parse(testInput);
      const endpoint = selectedVersion 
        ? `/api/v1/models/${model.name}/versions/${selectedVersion}/predict`
        : `/api/v1/models/${model.name}/predict`;
      
      const response = await apiClient.post(endpoint, { inputs: inputData });
      setTestResult(response.data);
    } catch (err: any) {
      if (err instanceof SyntaxError) {
        setTestError('Invalid JSON input');
      } else {
        setTestError(err.response?.data?.error?.message || 'Prediction failed');
      }
    } finally {
      setIsTesting(false);
    }
  };

  const formatBytes = (bytes: number) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
  };

  const handleDeleteModel = async () => {
    setIsDeleting(true);
    try {
      await apiClient.delete(`/api/models/${modelId}`);
      navigate('/');
    } catch (err: any) {
      setError(err.response?.data?.error?.message || 'Failed to delete model');
      setIsDeleteDialogOpen(false);
    } finally {
      setIsDeleting(false);
    }
  };

  const handleToggleVersionStatus = async (versionId: string, currentStatus: boolean) => {
    setVersionActionLoading(versionId);
    try {
      const action = currentStatus ? 'deactivate' : 'activate';
      const version = model?.versions.find(v => v.id === versionId);
      if (!version) return;

      await apiClient.put(`/api/models/${modelId}/versions/${version.version}/${action}`);
      await fetchModelDetails();
    } catch (err: any) {
      setError(err.response?.data?.error?.message || `Failed to ${currentStatus ? 'deactivate' : 'activate'} version`);
    } finally {
      setVersionActionLoading(null);
    }
  };

  const canManageModels = user?.role === 'admin' || user?.role === 'developer';

  if (isLoading) {
    return (
      <div className="flex justify-center items-center py-12">
        <div className="text-gray-600">Loading model details...</div>
      </div>
    );
  }

  if (error || !model) {
    return (
      <div className="p-4 bg-red-100 border border-red-400 text-red-700 rounded">
        {error || 'Model not found'}
      </div>
    );
  }

  const currentVersion = model.versions.find(v => v.version === selectedVersion);

  return (
    <div>
      <div className="mb-6">
        <button
          onClick={() => navigate('/')}
          className="text-blue-600 hover:text-blue-800 mb-4"
        >
          ← Back to Models
        </button>
        <div className="flex justify-between items-start">
          <div>
            <h2 className="text-3xl font-bold text-gray-900">{model.name}</h2>
            <p className="text-gray-600 mt-2">{model.description}</p>
          </div>
          {canManageModels && (
            <button
              onClick={() => setIsDeleteDialogOpen(true)}
              className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 flex items-center gap-2"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
              </svg>
              Delete Model
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Model Information */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <h3 className="text-xl font-semibold text-gray-900 mb-4">Model Information</h3>
          
          <div className="space-y-3">
            <div>
              <span className="text-gray-600 font-medium">Framework:</span>
              <span className="ml-2 px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm">
                {model.framework}
              </span>
            </div>
            
            <div>
              <span className="text-gray-600 font-medium">Created:</span>
              <span className="ml-2 text-gray-900">
                {new Date(model.created_at).toLocaleString()}
              </span>
            </div>
            
            <div>
              <span className="text-gray-600 font-medium">Total Versions:</span>
              <span className="ml-2 text-gray-900">{model.versions.length}</span>
            </div>
          </div>

          {/* Version Management */}
          <div className="mt-6">
            <label className="block text-gray-700 font-medium mb-2">
              Versions
            </label>
            <div className="space-y-2">
              {model.versions.map((version) => (
                <div
                  key={version.id}
                  className={`flex items-center justify-between p-3 border rounded-md ${
                    version.version === selectedVersion ? 'border-blue-500 bg-blue-50' : 'border-gray-300'
                  }`}
                >
                  <div className="flex items-center gap-3 flex-1">
                    <button
                      onClick={() => setSelectedVersion(version.version)}
                      className="text-left flex-1"
                    >
                      <div className="font-medium text-gray-900">
                        {version.version}
                        {version.is_default && (
                          <span className="ml-2 text-xs px-2 py-1 bg-purple-100 text-purple-800 rounded">
                            Default
                          </span>
                        )}
                      </div>
                    </button>
                    <div className="flex items-center gap-2">
                      <span className={`px-2 py-1 text-xs rounded ${
                        version.is_active 
                          ? 'bg-green-100 text-green-800' 
                          : 'bg-gray-100 text-gray-800'
                      }`}>
                        {version.is_active ? 'Active' : 'Inactive'}
                      </span>
                      {canManageModels && (
                        <button
                          onClick={() => handleToggleVersionStatus(version.id, version.is_active)}
                          disabled={versionActionLoading === version.id}
                          className={`px-3 py-1 text-xs rounded ${
                            version.is_active
                              ? 'bg-yellow-100 text-yellow-800 hover:bg-yellow-200'
                              : 'bg-green-100 text-green-800 hover:bg-green-200'
                          } disabled:opacity-50`}
                        >
                          {versionActionLoading === version.id
                            ? '...'
                            : version.is_active
                            ? 'Deactivate'
                            : 'Activate'}
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Version Details */}
          {currentVersion && (
            <div className="mt-6 p-4 bg-gray-50 rounded-md">
              <h4 className="font-semibold text-gray-900 mb-3">Version Details</h4>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-600">Size:</span>
                  <span className="text-gray-900">{formatBytes(currentVersion.size_bytes)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Status:</span>
                  <span className={`px-2 py-1 rounded text-xs ${
                    currentVersion.is_active 
                      ? 'bg-green-100 text-green-800' 
                      : 'bg-gray-100 text-gray-800'
                  }`}>
                    {currentVersion.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Created:</span>
                  <span className="text-gray-900">
                    {new Date(currentVersion.created_at).toLocaleDateString()}
                  </span>
                </div>
              </div>

              {currentVersion.metrics && Object.keys(currentVersion.metrics).length > 0 && (
                <div className="mt-4">
                  <h5 className="font-semibold text-gray-900 mb-2">Metrics</h5>
                  <div className="space-y-1 text-sm">
                    {Object.entries(currentVersion.metrics).map(([key, value]) => (
                      <div key={key} className="flex justify-between">
                        <span className="text-gray-600 capitalize">{key}:</span>
                        <span className="text-gray-900">{value}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* API Testing Panel */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <h3 className="text-xl font-semibold text-gray-900 mb-4">API Testing</h3>
          
          <div className="mb-4">
            <label className="block text-gray-700 font-medium mb-2">
              Input Data (JSON)
            </label>
            <textarea
              value={testInput}
              onChange={(e) => setTestInput(e.target.value)}
              className="w-full h-40 px-4 py-2 border border-gray-300 rounded-md font-mono text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder='{"text": "example input"}'
            />
          </div>

          <button
            onClick={handleTestPrediction}
            disabled={isTesting || !currentVersion?.is_active}
            className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded focus:outline-none focus:shadow-outline disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isTesting ? 'Testing...' : 'Test Prediction'}
          </button>

          {!currentVersion?.is_active && (
            <p className="mt-2 text-sm text-yellow-600">
              This version is not active. Activate it to test predictions.
            </p>
          )}

          {testError && (
            <div className="mt-4 p-3 bg-red-100 border border-red-400 text-red-700 rounded text-sm">
              {testError}
            </div>
          )}

          {testResult && (
            <div className="mt-4">
              <h4 className="font-semibold text-gray-900 mb-2">Prediction Result</h4>
              <pre className="bg-gray-50 p-4 rounded-md overflow-auto text-sm border border-gray-200">
                {JSON.stringify(testResult, null, 2)}
              </pre>
            </div>
          )}
        </div>
      </div>

      <ConfirmDialog
        isOpen={isDeleteDialogOpen}
        title="Delete Model"
        message={`Are you sure you want to delete "${model.name}"? This action cannot be undone and will delete all versions.`}
        confirmText="Delete"
        onConfirm={handleDeleteModel}
        onCancel={() => setIsDeleteDialogOpen(false)}
        isLoading={isDeleting}
      />
    </div>
  );
};

export default ModelDetail;
