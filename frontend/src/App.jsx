import { BrowserRouter as Router, Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Organizations from './pages/Organizations'
import OrganizationDetail from './pages/OrganizationDetail'
import FileUpload from './pages/FileUpload'
import FilesList from './pages/FilesList'
import FileDetail from './pages/FileDetail'

function App() {
  return (
    <Router>
      <Layout>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/organizations" element={<Organizations />} />
          <Route path="/organizations/:orgId" element={<OrganizationDetail />} />
          <Route path="/organizations/:orgId/upload" element={<FileUpload />} />
          <Route path="/organizations/:orgId/files" element={<FilesList />} />
          <Route path="/organizations/:orgId/files/:fileId" element={<FileDetail />} />
        </Routes>
      </Layout>
    </Router>
  )
}

export default App

