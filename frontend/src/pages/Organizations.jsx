import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Building2, Plus, Loader2 } from 'lucide-react'
import { createOrganization, listOrganizations } from '../api/client'

export default function Organizations() {
  const [organizations, setOrganizations] = useState([])
  const [loading, setLoading] = useState(true)
  const [creating, setCreating] = useState(false)
  const [showForm, setShowForm] = useState(false)
  const [orgName, setOrgName] = useState('')
  const navigate = useNavigate()

  useEffect(() => {
    loadOrganizations()
  }, [])

  const loadOrganizations = async () => {
    try {
      const data = await listOrganizations()
      setOrganizations(data.organizations || [])
    } catch (error) {
      console.error('Error loading organizations:', error)
      alert('Error loading organizations: ' + error.message)
    } finally {
      setLoading(false)
    }
  }

  const handleCreate = async (e) => {
    e.preventDefault()
    if (!orgName.trim()) return

    setCreating(true)
    try {
      const result = await createOrganization(orgName)
      alert('Organization created successfully!')
      setShowForm(false)
      setOrgName('')
      await loadOrganizations()
      // Navigate to the new organization
      navigate(`/organizations/${result.organization.id}`)
    } catch (error) {
      console.error('Error creating organization:', error)
      alert('Error creating organization: ' + (error.response?.data?.detail || error.message))
    } finally {
      setCreating(false)
    }
  }

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  return (
    <div>
      <div className="mb-8 flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-bold text-gray-900">Organizations</h2>
          <p className="mt-2 text-gray-600">
            Manage your organizations and their IP protection
          </p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="flex items-center space-x-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition-colors"
        >
          <Plus className="h-5 w-5" />
          <span>New Organization</span>
        </button>
      </div>

      {showForm && (
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">
            Create New Organization
          </h3>
          <form onSubmit={handleCreate}>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Organization Name
              </label>
              <input
                type="text"
                value={orgName}
                onChange={(e) => setOrgName(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                placeholder="Enter organization name"
                required
              />
            </div>
            <div className="flex space-x-3">
              <button
                type="submit"
                disabled={creating}
                className="px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-2"
              >
                {creating && <Loader2 className="h-4 w-4 animate-spin" />}
                <span>{creating ? 'Creating...' : 'Create'}</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  setShowForm(false)
                  setOrgName('')
                }}
                className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {organizations.map((org) => (
          <div
            key={org.id}
            onClick={() => navigate(`/organizations/${org.id}`)}
            className="bg-white rounded-lg shadow p-6 cursor-pointer hover:shadow-lg transition-shadow"
          >
            <div className="flex items-center mb-4">
              <Building2 className="h-8 w-8 text-primary-600" />
              <h3 className="ml-3 text-lg font-semibold text-gray-900">
                {org.name}
              </h3>
            </div>
            <p className="text-sm text-gray-500">
              Created {new Date(org.created_at).toLocaleDateString()}
            </p>
          </div>
        ))}
      </div>

      {organizations.length === 0 && !showForm && (
        <div className="bg-white rounded-lg shadow p-12 text-center">
          <Building2 className="mx-auto h-12 w-12 text-gray-400" />
          <h3 className="mt-2 text-sm font-medium text-gray-900">
            No organizations
          </h3>
          <p className="mt-1 text-sm text-gray-500">
            Get started by creating a new organization
          </p>
        </div>
      )}
    </div>
  )
}

