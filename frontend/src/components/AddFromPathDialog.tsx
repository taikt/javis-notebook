import { useState } from 'react';
import { Button } from './Button';
import { Input } from './Input';
import { sourcesApi } from '@/api/sources';
import type { AddFromPathResponse } from '@/api/sources';

interface AddFromPathDialogProps {
  notebookId: string;
  isOpen: boolean;
  onClose: () => void;
  onSuccess?: (result: AddFromPathResponse) => void;
}

export const AddFromPathDialog = ({ 
  notebookId, 
  isOpen, 
  onClose, 
  onSuccess 
}: AddFromPathDialogProps) => {
  const [path, setPath] = useState('');
  const [recursive, setRecursive] = useState(true);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<AddFromPathResponse | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!path.trim()) {
      setError('Please enter a file or folder path');
      return;
    }

    setIsLoading(true);
    setError('');
    setResult(null);

    try {
      console.log('📂 Adding from path:', path, 'recursive:', recursive);
      
      const response = await sourcesApi.addFromPath(notebookId, path.trim(), recursive);
      
      console.log('✅ Add from path result:', response);
      setResult(response);
      
      // Call success callback
      onSuccess?.(response);
      
      // Auto-close if all succeeded
      if (response.failed.length === 0) {
        setTimeout(() => {
          handleClose();
        }, 2000);
      }
      
    } catch (err) {
      console.error('❌ Add from path failed:', err);
      const axiosError = err as { response?: { data?: { detail?: string } } };
      const errorMsg = axiosError.response?.data?.detail || (err as Error).message || 'Failed to add sources';
      setError(errorMsg);
    } finally {
      setIsLoading(false);
    }
  };

  const handleClose = () => {
    setPath('');
    setRecursive(true);
    setError('');
    setResult(null);
    onClose();
  };

  return (
    <div 
      className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50"
      onClick={(e) => {
        if (e.target === e.currentTarget) handleClose();
      }}
    >
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-2xl mx-4 max-h-[90vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="px-6 py-4 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-xl font-semibold text-gray-900">
            📂 Add from Local Path
          </h2>
          <button
            onClick={handleClose}
            className="text-gray-400 hover:text-gray-600 transition-colors"
            disabled={isLoading}
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Body */}
        <div className="px-6 py-4 overflow-y-auto flex-1">
          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Path Input */}
            <Input
              label="File or Folder Path"
              placeholder="C:\Users\YourName\Documents\MyFolder or /home/user/documents"
              value={path}
              onChange={(e) => setPath(e.target.value)}
              disabled={isLoading}
              error={error}
              helperText="Enter absolute path to a file or folder"
              leftIcon={
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
                </svg>
              }
            />

            {/* Recursive Checkbox */}
            <label className="flex items-start gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={recursive}
                onChange={(e) => setRecursive(e.target.checked)}
                disabled={isLoading}
                className="mt-1 w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-2 focus:ring-blue-500"
              />
              <div>
                <div className="text-sm font-medium text-gray-700">
                  Scan subfolders recursively
                </div>
                <div className="text-xs text-gray-500 mt-0.5">
                  If enabled, will scan all subfolders for supported files
                </div>
              </div>
            </label>

            {/* Info Box */}
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <div className="flex gap-3">
                <svg className="w-5 h-5 text-blue-600 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <div className="text-sm text-blue-900">
                  <p className="font-medium mb-1">Supported file types:</p>
                  <p className="text-blue-700">
                    PDF, DOCX, DOCM, TXT, MD, Python, Java, C/C++, JavaScript, TypeScript, JSON, CSV, XLSX, XLSM, PPTX, PPTM
                  </p>
                </div>
              </div>
            </div>

            {/* Result Display */}
            {result && (
              <div className="bg-gray-50 border border-gray-200 rounded-lg p-4 space-y-3">
                <div className="flex items-center gap-2 text-sm font-medium text-gray-900">
                  <svg className="w-5 h-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  Processing Complete
                </div>
                
                <div className="grid grid-cols-3 gap-3 text-sm">
                  <div className="bg-white rounded p-3 text-center">
                    <div className="text-2xl font-bold text-gray-900">{result.total_files}</div>
                    <div className="text-xs text-gray-600 mt-1">Total Files</div>
                  </div>
                  <div className="bg-green-50 rounded p-3 text-center">
                    <div className="text-2xl font-bold text-green-600">{result.added.length}</div>
                    <div className="text-xs text-green-700 mt-1">Added</div>
                  </div>
                  <div className="bg-red-50 rounded p-3 text-center">
                    <div className="text-2xl font-bold text-red-600">{result.failed.length}</div>
                    <div className="text-xs text-red-700 mt-1">Failed</div>
                  </div>
                </div>

                {/* Failed Files List */}
                {result.failed.length > 0 && (
                  <details className="text-sm">
                    <summary className="cursor-pointer text-red-600 hover:text-red-700 font-medium">
                      View failed files ({result.failed.length})
                    </summary>
                    <div className="mt-2 space-y-1 max-h-32 overflow-y-auto">
                      {result.failed.map((f, i) => (
                        <div key={i} className="bg-red-50 rounded p-2 text-xs">
                          <div className="font-mono text-red-900 truncate">{f.file_path}</div>
                          <div className="text-red-600 mt-0.5">{f.error}</div>
                        </div>
                      ))}
                    </div>
                  </details>
                )}
              </div>
            )}
          </form>
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-gray-200 flex justify-end gap-3">
          <Button
            variant="outline"
            onClick={handleClose}
            disabled={isLoading}
          >
            {result ? 'Close' : 'Cancel'}
          </Button>
          
          {!result && (
            <Button
              variant="primary"
              onClick={handleSubmit}
              isLoading={isLoading}
              leftIcon={
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                </svg>
              }
            >
              {isLoading ? 'Adding...' : 'Add Sources'}
            </Button>
          )}
        </div>
      </div>
    </div>
  );
};
