import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { Building2, Wallet, Shield, RefreshCw, Upload, FileText, ExternalLink } from 'lucide-react'
import { getOrganization, syncWallet } from '../api/client'

export default function OrganizationDetail() {
  const { orgId } = useParams()
  const [org, setOrg] = useState(null)
  const [wallet, setWallet] = useState(null)
  const [did, setDid] = useState(null)
  const [loading, setLoading] = useState(true)
  const [syncing, setSyncing] = useState(false)

  useEffect(() => {
    loadData()
  }, [orgId])

  const loadData = async () => {
    try {
      const data = await getOrganization(orgId)
      setOrg(data.organization)
      setWallet(data.wallet)
      setDid(data.did)
    } catch (error) {
      console.error('Error loading organization:', error)
      alert('Error loading organization: ' + error.message)
    } finally {
      setLoading(false)
    }
  }

  const handleSyncWallet = async () => {
    setSyncing(true)
    try {
      const result = await syncWallet(orgId)
      setWallet((prev) => ({ ...prev, ...result }))
      alert('Wallet synced successfully!')
    } catch (error) {
      console.error('Error syncing wallet:', error)
      alert('Error syncing wallet: ' + error.message)
    } finally {
      setSyncing(false)
    }
  }

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  if (!org) {
    return <div>Organization not found</div>
  }

  const xrplExplorerUrl = wallet
    ? `https://${wallet.xrpl_address.includes('testnet') ? 'testnet' : ''}xrpl.org/accounts/${wallet.xrpl_address}`
    : null

  return (
    <div>
      <div className="mb-8">
        <div className="flex items-center space-x-3 mb-2">
          <Building2 className="h-8 w-8 text-primary-600" />
          <h2 className="text-3xl font-bold text-gray-900">{org.name}</h2>
        </div>
        <p className="text-gray-600">
          Organization details, wallet, and DID information
        </p>
      </div>

      {/* Action Buttons */}
      <div className="flex space-x-4 mb-6">
        <Link
          to={`/organizations/${orgId}/upload`}
          className="flex items-center space-x-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
        >
          <Upload className="h-5 w-5" />
          <span>Upload File</span>
        </Link>
        <Link
          to={`/organizations/${orgId}/files`}
          className="flex items-center space-x-2 px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 transition-colors"
        >
          <FileText className="h-5 w-5" />
          <span>View Files</span>
        </Link>
      </div>

      {/* Wallet Info */}
      {wallet && (
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center space-x-2">
              <Wallet className="h-6 w-6 text-primary-600" />
              <h3 className="text-lg font-semibold text-gray-900">Wallet</h3>
            </div>
            <button
              onClick={handleSyncWallet}
              disabled={syncing}
              className="flex items-center space-x-2 px-3 py-1 text-sm bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 disabled:opacity-50"
            >
              <RefreshCw className={`h-4 w-4 ${syncing ? 'animate-spin' : ''}`} />
              <span>Sync</span>
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <p className="text-sm text-gray-600">XRPL Address</p>
              <p className="text-sm font-mono text-gray-900 break-all">
                {wallet.xrpl_address}
              </p>
              {xrplExplorerUrl && (
                <a
                  href={xrplExplorerUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center space-x-1 text-sm text-primary-600 hover:text-primary-700 mt-1"
                >
                  <span>View on XRPL Explorer</span>
                  <ExternalLink className="h-3 w-3" />
                </a>
              )}
            </div>
            <div>
              <p className="text-sm text-gray-600">Balance</p>
              <p className="text-lg font-semibold text-gray-900">
                {wallet.balance_xrp?.toFixed(6) || '0.000000'} XRP
              </p>
            </div>
            <div>
              <p className="text-sm text-gray-600">Status</p>
              <span
                className={`inline-block px-2 py-1 text-xs font-semibold rounded ${
                  wallet.status === 'ACTIVE'
                    ? 'bg-green-100 text-green-800'
                    : 'bg-yellow-100 text-yellow-800'
                }`}
              >
                {wallet.status}
              </span>
            </div>
            <div>
              <p className="text-sm text-gray-600">Sequence</p>
              <p className="text-sm font-mono text-gray-900">{wallet.sequence || 0}</p>
            </div>
          </div>
        </div>
      )}

      {/* DID Info */}
      {did && (
        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center space-x-2 mb-4">
            <Shield className="h-6 w-6 text-primary-600" />
            <h3 className="text-lg font-semibold text-gray-900">DID (Decentralized Identifier)</h3>
          </div>
          <div className="space-y-3">
            <div>
              <p className="text-sm text-gray-600">DID ID</p>
              <p className="text-sm font-mono text-gray-900 break-all">{did.did_id}</p>
            </div>
            {did.tx_hash && (
              <div>
                <p className="text-sm text-gray-600">Transaction Hash</p>
                <p className="text-sm font-mono text-gray-900 break-all">{did.tx_hash}</p>
                <a
                  href={`https://${wallet?.xrpl_address?.includes('testnet') ? 'testnet' : ''}xrpl.org/transactions/${did.tx_hash}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center space-x-1 text-sm text-primary-600 hover:text-primary-700 mt-1"
                >
                  <span>View Transaction</span>
                  <ExternalLink className="h-3 w-3" />
                </a>
              </div>
            )}
            {did.ledger_index && (
              <div>
                <p className="text-sm text-gray-600">Ledger Index</p>
                <p className="text-sm font-mono text-gray-900">{did.ledger_index}</p>
              </div>
            )}
          </div>
        </div>
      )}

      {!wallet && !did && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <p className="text-sm text-yellow-800">
            Wallet and DID are being set up. Please wait a moment and refresh.
          </p>
        </div>
      )}
    </div>
  )
}

