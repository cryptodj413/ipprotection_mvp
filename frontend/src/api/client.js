import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Organizations
export const createOrganization = async (name) => {
  const response = await apiClient.post('/api/organizations', null, {
    params: { name },
  })
  return response.data
}

export const listOrganizations = async () => {
  const response = await apiClient.get('/api/organizations')
  return response.data
}

export const getOrganization = async (orgId) => {
  const response = await apiClient.get(`/api/organizations/${orgId}`)
  return response.data
}

// Files
export const uploadFile = async (orgId, file, projectFolder = null) => {
  const formData = new FormData()
  formData.append('file', file)
  if (projectFolder) {
    formData.append('project_folder', projectFolder)
  }
  
  const response = await apiClient.post(
    `/api/organizations/${orgId}/files`,
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    }
  )
  return response.data
}

export const listFiles = async (orgId) => {
  const response = await apiClient.get(`/api/organizations/${orgId}/files`)
  return response.data
}

export const getFileDetails = async (orgId, fileId) => {
  const response = await apiClient.get(`/api/organizations/${orgId}/files/${fileId}`)
  return response.data
}

// Wallet
export const syncWallet = async (orgId) => {
  const response = await apiClient.post(`/api/organizations/${orgId}/wallet/sync`)
  return response.data
}

export default apiClient

