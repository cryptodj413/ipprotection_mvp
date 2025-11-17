# IP Protection Platform - Frontend

Modern React frontend for the IP Protection Platform using XRPL.

## Features

- 🏢 Organization management
- 💼 Wallet and DID information display
- 📤 File upload with blockchain proof anchoring
- 📋 File listing with status indicators
- 🔍 Detailed file view with blockchain proof
- 🎨 Modern, responsive UI with Tailwind CSS

## Setup

1. **Install dependencies**:
```bash
cd frontend
npm install
```

2. **Configure API URL** (optional):
Create `.env` file:
```
VITE_API_URL=http://localhost:8000
```

3. **Start development server**:
```bash
npm run dev
```

The frontend will be available at `http://localhost:3000`

## Build for Production

```bash
npm run build
```

The built files will be in the `dist/` directory.

## Project Structure

```
frontend/
├── src/
│   ├── api/           # API client functions
│   ├── components/    # Reusable components
│   ├── pages/         # Page components
│   ├── App.jsx        # Main app component
│   └── main.jsx       # Entry point
├── index.html
└── package.json
```

## Pages

- **Dashboard** (`/`): Overview of organizations and stats
- **Organizations** (`/organizations`): List and create organizations
- **Organization Detail** (`/organizations/:orgId`): View wallet, DID, and actions
- **File Upload** (`/organizations/:orgId/upload`): Upload files with blockchain anchoring
- **Files List** (`/organizations/:orgId/files`): View all protected files
- **File Detail** (`/organizations/:orgId/files/:fileId`): View file details and blockchain proof

## Technologies

- **React 18**: UI framework
- **React Router**: Navigation
- **Vite**: Build tool
- **Tailwind CSS**: Styling
- **Axios**: HTTP client
- **Lucide React**: Icons
- **date-fns**: Date formatting

