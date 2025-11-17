import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Upload, FileText, Loader2, CheckCircle, X } from 'lucide-react'
import { uploadFile } from '../api/client'

export default function FileUpload() {
  const { orgId } = useParams()
  const navigate = useNavigate()
  const [file, setFile] = useState(null)
  const [projectFolder, setProjectFolder] = useState('')
  const [uploading, setUploading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0]
    if (selectedFile) {
      setFile(selectedFile)
      setError(null)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!file) {
      setError('Please select a file')
      return
    }

    setUploading(true)
    setError(null)
    setResult(null)

    try {
      const data = await uploadFile(orgId, file, projectFolder || null)
      setResult(data)
      // Reset form
      setFile(null)
      setProjectFolder('')
      e.target.reset()
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div>
      <div className="mb-8">
        <h2 className="text-3xl font-bold text-gray-900">Upload File</h2>
        <p className="mt-2 text-gray-600">
          Upload a file to create an immutable blockchain proof
        </p>
      </div>

      <div className="bg-white rounded-lg shadow p-6 max-w-2xl">
        <form onSubmit={handleSubmit}>
          <div className="mb-6">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Select File
            </label>
            <div className="mt-1 flex justify-center px-6 pt-5 pb-6 border-2 border-gray-300 border-dashed rounded-md hover:border-primary-400 transition-colors">
              <div className="space-y-1 text-center">
                <Upload className="mx-auto h-12 w-12 text-gray-400" />
                <div className="flex text-sm text-gray-600">
                  <label className="relative cursor-pointer bg-white rounded-md font-medium text-primary-600 hover:text-primary-500 focus-within:outline-none">
                    <span>Upload a file</span>
                    <input
                      type="file"
                      className="sr-only"
                      onChange={handleFileChange}
                      disabled={uploading}
                    />
                  </label>
                  <p className="pl-1">or drag and drop</p>
                </div>
                {file && (
                  <p className="text-xs text-gray-500 mt-2">
                    Selected: {file.name} ({(file.size / 1024).toFixed(2)} KB)
                  </p>
                )}
              </div>
            </div>
          </div>

          <div className="mb-6">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Project Folder (Optional)
            </label>
            <input
              type="text"
              value={projectFolder}
              onChange={(e) => setProjectFolder(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
              placeholder="e.g., Project Alpha / Documents"
              disabled={uploading}
            />
          </div>

          {error && (
            <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-md flex items-start">
              <X className="h-5 w-5 text-red-600 mt-0.5 mr-3" />
              <p className="text-sm text-red-800">{error}</p>
            </div>
          )}

          {result && (
            <div className="mb-6 p-4 bg-green-50 border border-green-200 rounded-md">
              <div className="flex items-start">
                <CheckCircle className="h-5 w-5 text-green-600 mt-0.5 mr-3" />
                <div className="flex-1">
                  <p className="text-sm font-medium text-green-800 mb-2">
                    File uploaded and proof anchored successfully!
                  </p>
                  <div className="space-y-1 text-sm text-green-700">
                    <p>
                      <span className="font-medium">File Hash:</span>{' '}
                      <span className="font-mono text-xs">{result.file.file_hash}</span>
                    </p>
                    {result.blockchain_proof?.tx_hash && (
                      <p>
                        <span className="font-medium">Transaction Hash:</span>{' '}
                        <span className="font-mono text-xs">
                          {result.blockchain_proof.tx_hash}
                        </span>
                      </p>
                    )}
                    {result.blockchain_proof?.ledger_index && (
                      <p>
                        <span className="font-medium">Ledger Index:</span>{' '}
                        {result.blockchain_proof.ledger_index}
                      </p>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}

          <div className="flex space-x-3">
            <button
              type="submit"
              disabled={!file || uploading}
              className="flex items-center space-x-2 px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {uploading && <Loader2 className="h-4 w-4 animate-spin" />}
              <span>{uploading ? 'Uploading...' : 'Upload & Anchor Proof'}</span>
            </button>
            <button
              type="button"
              onClick={() => navigate(`/organizations/${orgId}/files`)}
              className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
            >
              View Files
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

