import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { FileText, CheckCircle, ExternalLink, Shield, Copy } from 'lucide-react'
import { getFileDetails } from '../api/client'
import { format } from 'date-fns'

export default function FileDetail() {
  const { orgId, fileId } = useParams()
  const [file, setFile] = useState(null)
  const [proof, setProof] = useState(null)
  const [did, setDid] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadFileDetails()
  }, [orgId, fileId])

  const loadFileDetails = async () => {
    try {
      const data = await getFileDetails(orgId, fileId)
      setFile(data.file)
      setProof(data.blockchain_proof)
      setDid(data.did)
    } catch (error) {
      console.error('Error loading file details:', error)
      alert('Error loading file details: ' + error.message)
    } finally {
      setLoading(false)
    }
  }

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text)
    alert('Copied to clipboard!')
  }

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  if (!file) {
    return <div>File not found</div>
  }

  const xrplTxUrl = proof?.tx_hash
    ? `https://testnet.xrpl.org/transactions/${proof.tx_hash}`
    : null

  return (
    <div>
      <div className="mb-8">
        <Link
          to={`/organizations/${orgId}/files`}
          className="text-primary-600 hover:text-primary-700 text-sm mb-4 inline-block"
        >
          ← Back to Files
        </Link>
        <div className="flex items-center space-x-3 mt-2">
          <FileText className="h-8 w-8 text-primary-600" />
          <h2 className="text-3xl font-bold text-gray-900">{file.file_name}</h2>
        </div>
      </div>

      {/* File Information */}
      <div className="bg-white rounded-lg shadow p-6 mb-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">File Information</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <p className="text-sm text-gray-600">File Name</p>
            <p className="text-sm font-medium text-gray-900">{file.file_name}</p>
          </div>
          <div>
            <p className="text-sm text-gray-600">File Size</p>
            <p className="text-sm font-medium text-gray-900">
              {(file.file_size / 1024).toFixed(2)} KB
            </p>
          </div>
          <div>
            <p className="text-sm text-gray-600">MIME Type</p>
            <p className="text-sm font-medium text-gray-900">{file.mime_type || 'N/A'}</p>
          </div>
          <div>
            <p className="text-sm text-gray-600">Uploaded</p>
            <p className="text-sm font-medium text-gray-900">
              {format(new Date(file.created_at), 'PPpp')}
            </p>
          </div>
          {file.project_folder && (
            <div>
              <p className="text-sm text-gray-600">Project Folder</p>
              <p className="text-sm font-medium text-gray-900">{file.project_folder}</p>
            </div>
          )}
        </div>
      </div>

      {/* Blockchain Proof */}
      {proof ? (
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <div className="flex items-center space-x-2 mb-4">
            <CheckCircle className="h-6 w-6 text-green-600" />
            <h3 className="text-lg font-semibold text-gray-900">
              Blockchain Proof (Confirmed)
            </h3>
          </div>
          <div className="space-y-4">
            <div>
              <div className="flex items-center justify-between mb-1">
                <p className="text-sm text-gray-600">Transaction Hash</p>
                <button
                  onClick={() => copyToClipboard(proof.tx_hash)}
                  className="text-primary-600 hover:text-primary-700"
                >
                  <Copy className="h-4 w-4" />
                </button>
              </div>
              <p className="text-sm font-mono text-gray-900 break-all bg-gray-50 p-2 rounded">
                {proof.tx_hash}
              </p>
              {xrplTxUrl && (
                <a
                  href={xrplTxUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center space-x-1 text-sm text-primary-600 hover:text-primary-700 mt-2"
                >
                  <span>View on XRPL Explorer</span>
                  <ExternalLink className="h-3 w-3" />
                </a>
              )}
            </div>
            <div>
              <p className="text-sm text-gray-600">Ledger Index</p>
              <p className="text-sm font-mono text-gray-900">{proof.ledger_index}</p>
            </div>
            <div>
              <p className="text-sm text-gray-600">Status</p>
              <span className="inline-block px-2 py-1 text-xs font-semibold rounded bg-green-100 text-green-800">
                {proof.status}
              </span>
            </div>
            {proof.confirmed_at && (
              <div>
                <p className="text-sm text-gray-600">Confirmed At</p>
                <p className="text-sm font-medium text-gray-900">
                  {format(new Date(proof.confirmed_at), 'PPpp')}
                </p>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 mb-6">
          <p className="text-sm text-yellow-800">
            Blockchain proof is pending. Please wait a moment and refresh.
          </p>
        </div>
      )}

      {/* File Hash */}
      <div className="bg-white rounded-lg shadow p-6 mb-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">File Hash (SHA-256)</h3>
        <div className="flex items-center justify-between">
          <p className="text-sm font-mono text-gray-900 break-all bg-gray-50 p-2 rounded flex-1 mr-2">
            {file.file_hash}
          </p>
          <button
            onClick={() => copyToClipboard(file.file_hash)}
            className="text-primary-600 hover:text-primary-700 p-2"
          >
            <Copy className="h-5 w-5" />
          </button>
        </div>
      </div>

      {/* DID Information */}
      {did && (
        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center space-x-2 mb-4">
            <Shield className="h-6 w-6 text-primary-600" />
            <h3 className="text-lg font-semibold text-gray-900">Organization DID</h3>
          </div>
          <div className="space-y-3">
            <div>
              <div className="flex items-center justify-between mb-1">
                <p className="text-sm text-gray-600">DID ID</p>
                <button
                  onClick={() => copyToClipboard(did.did_id)}
                  className="text-primary-600 hover:text-primary-700"
                >
                  <Copy className="h-4 w-4" />
                </button>
              </div>
              <p className="text-sm font-mono text-gray-900 break-all bg-gray-50 p-2 rounded">
                {did.did_id}
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

