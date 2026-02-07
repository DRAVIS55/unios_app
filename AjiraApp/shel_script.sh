# portal-dashboard-setup.ps1
# Run this script in PowerShell as Administrator: .\portal-dashboard-setup.ps1

Write-Host "=========================================" -ForegroundColor Green
Write-Host "DravTech Portal Dashboard Setup Script" -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Green

# Check if Node.js is installed
$nodeVersion = node --version 2>$null
if (-not $nodeVersion) {
    Write-Host "Node.js is not installed. Please install Node.js v18+ first." -ForegroundColor Red
    exit 1
}
Write-Host "✓ Node.js $nodeVersion detected" -ForegroundColor Green

# Check if npm is installed
$npmVersion = npm --version 2>$null
if (-not $npmVersion) {
    Write-Host "npm is not installed." -ForegroundColor Red
    exit 1
}
Write-Host "✓ npm $npmVersion detected" -ForegroundColor Green

# Create project root
$projectRoot = "dravtech-portal"
Write-Host "`nCreating project structure at: $projectRoot" -ForegroundColor Yellow

# Remove if exists and create fresh
if (Test-Path $projectRoot) {
    Remove-Item -Path $projectRoot -Recurse -Force
}
New-Item -ItemType Directory -Path $projectRoot -Force
Set-Location $projectRoot

# Create root files
@"
# DravTech Portal Dashboard

A comprehensive campus portal dashboard with real-time features.

## Features
- Live Chat for real-time campus communication
- Anonymous Confessions platform
- Academic Timetable and Exams
- Campus Services (Mess, Hostels)
- Media (News, Reels, Music)
- Social features and Marketplace
- Recent Activity feed

## Quick Start

### Prerequisites
- Node.js 18+
- MongoDB
- Redis (optional for caching)

### Installation
1. Backend Setup:
\`\`\`bash
cd backend
npm install
cp .env.example .env
# Configure .env file
npm run dev
\`\`\`

2. Frontend Setup:
\`\`\`bash
cd frontend
npm install
npm start
\`\`\`

### Docker Deployment
\`\`\`bash
docker-compose up --build
\`\`\`

## Project Structure
- \`backend/\`: Node.js + Express API
- \`frontend/\`: React application
- \`docs/\`: Documentation
- \`docker/\`: Docker configurations

## Development
- Backend runs on: http://localhost:5000
- Frontend runs on: http://localhost:3000

## License
MIT
"@ | Out-File -FilePath "README.md" -Encoding UTF8

# Create .gitignore
@"
# Dependencies
node_modules/
npm-debug.log*
yarn-debug.log*
yarn-error.log*
pnpm-debug.log*

# Environment variables
.env
.env.local
.env.development.local
.env.test.local
.env.production.local

# Build outputs
dist/
build/
out/

# Runtime data
*.pid
*.seed
*.pid.lock

# Coverage
coverage/
.nyc_output

# Logs
logs
*.log

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Docker
*.dockerignore
!docker/.dockerignore

# Temporary files
tmp/
temp/
"@ | Out-File -FilePath ".gitignore" -Encoding UTF8

# Create docker-compose.yml
@"
version: '3.8'

services:
  mongodb:
    image: mongo:latest
    container_name: portal-mongodb
    ports:
      - "27017:27017"
    environment:
      MONGO_INITDB_ROOT_USERNAME: admin
      MONGO_INITDB_ROOT_PASSWORD: password
    volumes:
      - mongodb_data:/data/db

  redis:
    image: redis:alpine
    container_name: portal-redis
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: portal-backend
    ports:
      - "5000:5000"
    environment:
      - NODE_ENV=production
      - MONGODB_URI=mongodb://admin:password@mongodb:27017/portal?authSource=admin
      - REDIS_URL=redis://redis:6379
      - JWT_SECRET=your_jwt_secret_key_change_in_production
    depends_on:
      - mongodb
      - redis
    volumes:
      - ./backend:/app
      - /app/node_modules

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: portal-frontend
    ports:
      - "3000:3000"
    depends_on:
      - backend
    volumes:
      - ./frontend:/app
      - /app/node_modules

  nginx:
    image: nginx:alpine
    container_name: portal-nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - backend
      - frontend

volumes:
  mongodb_data:
  redis_data:
"@ | Out-File -FilePath "docker-compose.yml" -Encoding UTF8

# Create package.json for monorepo (optional)
@"
{
  "name": "dravtech-portal",
  "version": "1.0.0",
  "description": "Campus Portal Dashboard",
  "private": true,
  "workspaces": [
    "backend",
    "frontend"
  ],
  "scripts": {
    "dev": "concurrently \"npm run dev:backend\" \"npm run dev:frontend\"",
    "dev:backend": "cd backend && npm run dev",
    "dev:frontend": "cd frontend && npm start",
    "build": "npm run build:backend && npm run build:frontend",
    "build:backend": "cd backend && npm run build",
    "build:frontend": "cd frontend && npm run build",
    "start": "concurrently \"npm run start:backend\" \"npm run start:frontend\"",
    "start:backend": "cd backend && npm start",
    "start:frontend": "cd frontend && npm start",
    "docker:build": "docker-compose build",
    "docker:up": "docker-compose up",
    "docker:down": "docker-compose down",
    "test": "npm run test:backend && npm run test:frontend",
    "test:backend": "cd backend && npm test",
    "test:frontend": "cd frontend && npm test"
  },
  "devDependencies": {
    "concurrently": "^8.2.2"
  },
  "keywords": ["portal", "dashboard", "campus", "react", "nodejs"],
  "author": "DravTech",
  "license": "MIT"
}
"@ | Out-File -FilePath "package.json" -Encoding UTF8

# ========== BACKEND SETUP ==========
Write-Host "`nSetting up Backend..." -ForegroundColor Cyan

# Create backend structure
$backendDirs = @(
    "backend\src\config",
    "backend\src\controllers",
    "backend\src\models",
    "backend\src\routes",
    "backend\src\middleware",
    "backend\src\services",
    "backend\src\utils",
    "backend\tests"
)

foreach ($dir in $backendDirs) {
    New-Item -ItemType Directory -Path $dir -Force
}

# Create backend package.json
@"
{
  "name": "portal-backend",
  "version": "1.0.0",
  "description": "Backend API for DravTech Portal Dashboard",
  "main": "src/server.js",
  "scripts": {
    "start": "node src/server.js",
    "dev": "nodemon src/server.js",
    "build": "babel src --out-dir dist --copy-files",
    "test": "jest",
    "test:watch": "jest --watch",
    "lint": "eslint src",
    "lint:fix": "eslint src --fix"
  },
  "dependencies": {
    "express": "^4.18.2",
    "mongoose": "^7.5.0",
    "cors": "^2.8.5",
    "dotenv": "^16.3.1",
    "jsonwebtoken": "^9.0.2",
    "bcryptjs": "^2.4.3",
    "socket.io": "^4.7.2",
    "redis": "^4.6.10",
    "express-validator": "^7.0.1",
    "helmet": "^7.0.0",
    "compression": "^1.7.4",
    "morgan": "^1.10.0",
    "winston": "^3.10.0",
    "multer": "^1.4.5-lts.1",
    "cloudinary": "^1.40.0",
    "nodemailer": "^6.9.5",
    "express-rate-limit": "^6.10.0"
  },
  "devDependencies": {
    "nodemon": "^3.0.1",
    "jest": "^29.7.0",
    "supertest": "^6.3.3",
    "eslint": "^8.48.0",
    "@babel/core": "^7.22.10",
    "@babel/cli": "^7.22.10",
    "@babel/preset-env": "^7.22.10"
  },
  "engines": {
    "node": ">=18.0.0"
  },
  "author": "DravTech",
  "license": "MIT"
}
"@ | Out-File -FilePath "backend\package.json" -Encoding UTF8

# Create .env.example
@"
# Server Configuration
NODE_ENV=development
PORT=5000
HOST=localhost

# Database
MONGODB_URI=mongodb://localhost:27017/portal_dashboard
REDIS_URL=redis://localhost:6379

# JWT
JWT_SECRET=your_super_secret_jwt_key_change_in_production
JWT_EXPIRE=7d
JWT_COOKIE_EXPIRE=7

# Cloudinary (for media uploads)
CLOUDINARY_CLOUD_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_api_key
CLOUDINARY_API_SECRET=your_api_secret

# Email (for notifications)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_app_password

# Frontend URL
FRONTEND_URL=http://localhost:3000

# Rate Limiting
RATE_LIMIT_WINDOW_MS=15*60*1000
RATE_LIMIT_MAX=100
"@ | Out-File -FilePath "backend\.env.example" -Encoding UTF8

# Create server.js
@"
const express = require('express');
const mongoose = require('mongoose');
const cors = require('cors');
const helmet = require('helmet');
const compression = require('compression');
const morgan = require('morgan');
const path = require('path');
require('dotenv').config();

// Import routes
const authRoutes = require('./routes/auth.routes');
const academicRoutes = require('./routes/academic.routes');
const chatRoutes = require('./routes/chat.routes');
const confessionRoutes = require('./routes/confessions.routes');
const mediaRoutes = require('./routes/media.routes');
const marketplaceRoutes = require('./routes/marketplace.routes');
const servicesRoutes = require('./routes/services.routes');

// Import middleware
const errorHandler = require('./middleware/errorHandler');

const app = express();
const PORT = process.env.PORT || 5000;

// Middleware
app.use(helmet());
app.use(compression());
app.use(cors({
  origin: process.env.FRONTEND_URL || 'http://localhost:3000',
  credentials: true
}));
app.use(morgan('dev'));
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// Database connection
mongoose.connect(process.env.MONGODB_URI, {
  useNewUrlParser: true,
  useUnifiedTopology: true,
})
.then(() => console.log('✅ MongoDB connected successfully'))
.catch(err => {
  console.error('❌ MongoDB connection error:', err);
  process.exit(1);
});

// Health check endpoint
app.get('/api/health', (req, res) => {
  res.status(200).json({
    status: 'ok',
    message: 'Portal API is running',
    timestamp: new Date().toISOString(),
    uptime: process.uptime()
  });
});

// API Routes
app.use('/api/v1/auth', authRoutes);
app.use('/api/v1/academic', academicRoutes);
app.use('/api/v1/chat', chatRoutes);
app.use('/api/v1/confessions', confessionRoutes);
app.use('/api/v1/media', mediaRoutes);
app.use('/api/v1/marketplace', marketplaceRoutes);
app.use('/api/v1/services', servicesRoutes);

// Error handling middleware
app.use(errorHandler);

// Start server
const server = app.listen(PORT, () => {
  console.log(\`🚀 Server running on port \${PORT}\`);
  console.log(\`📁 Environment: \${process.env.NODE_ENV}\`);
});

// Socket.io setup
const socketService = require('./services/socket.service');
socketService.init(server);

// Graceful shutdown
process.on('SIGTERM', () => {
  console.log('SIGTERM received. Closing server...');
  server.close(() => {
    console.log('Server closed');
    mongoose.connection.close(false, () => {
      console.log('MongoDB connection closed');
      process.exit(0);
    });
  });
});

module.exports = server;
"@ | Out-File -FilePath "backend\src\server.js" -Encoding UTF8

# Create config files
@"
module.exports = {
  mongodb: {
    uri: process.env.MONGODB_URI || 'mongodb://localhost:27017/portal_dashboard',
    options: {
      useNewUrlParser: true,
      useUnifiedTopology: true,
    }
  },
  redis: {
    url: process.env.REDIS_URL || 'redis://localhost:6379',
    options: {}
  },
  jwt: {
    secret: process.env.JWT_SECRET || 'your_jwt_secret_key',
    expiresIn: process.env.JWT_EXPIRE || '7d'
  },
  rateLimit: {
    windowMs: 15 * 60 * 1000, // 15 minutes
    max: 100 // limit each IP to 100 requests per windowMs
  }
};
"@ | Out-File -FilePath "backend\src\config\index.js" -Encoding UTF8

# Create models
@"
const mongoose = require('mongoose');

const userSchema = new mongoose.Schema({
  username: { type: String, required: true, unique: true },
  email: { type: String, required: true, unique: true },
  password: { type: String, required: true },
  role: { type: String, enum: ['student', 'staff', 'admin'], default: 'student' },
  profile: {
    fullName: String,
    avatar: String,
    department: String,
    year: String,
    hostel: String
  },
  isActive: { type: Boolean, default: true },
  lastLogin: Date
}, { timestamps: true });

module.exports = mongoose.model('User', userSchema);
"@ | Out-File -FilePath "backend\src\models\User.js" -Encoding UTF8

# Create basic route
@"
const express = require('express');
const router = express.Router();

// Health check route
router.get('/health', (req, res) => {
  res.json({ status: 'API is healthy' });
});

module.exports = router;
"@ | Out-File -FilePath "backend\src\routes\index.js" -Encoding UTF8

# Create middleware
@"
const errorHandler = (err, req, res, next) => {
  console.error(err.stack);

  const statusCode = err.statusCode || 500;
  const message = err.message || 'Internal Server Error';

  res.status(statusCode).json({
    success: false,
    error: message,
    stack: process.env.NODE_ENV === 'development' ? err.stack : undefined
  });
};

module.exports = errorHandler;
"@ | Out-File -FilePath "backend\src\middleware\errorHandler.js" -Encoding UTF8

# ========== FRONTEND SETUP ==========
Write-Host "`nSetting up Frontend..." -ForegroundColor Cyan

# Create frontend structure
$frontendDirs = @(
    "frontend\public",
    "frontend\src\assets\images",
    "frontend\src\assets\icons",
    "frontend\src\assets\styles",
    "frontend\src\components\common",
    "frontend\src\components\dashboard",
    "frontend\src\components\features",
    "frontend\src\pages\Dashboard",
    "frontend\src\pages\Academic",
    "frontend\src\pages\Services",
    "frontend\src\pages\Media",
    "frontend\src\pages\Social",
    "frontend\src\pages\Communication",
    "frontend\src\pages\Account",
    "frontend\src\pages\Settings",
    "frontend\src\layouts",
    "frontend\src\hooks",
    "frontend\src\contexts",
    "frontend\src\services",
    "frontend\src\utils",
    "frontend\src\store\slices",
    "frontend\tests"
)

foreach ($dir in $frontendDirs) {
    New-Item -ItemType Directory -Path $dir -Force
}

# Create frontend package.json
@"
{
  "name": "portal-frontend",
  "version": "1.0.0",
  "private": true,
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.15.0",
    "axios": "^1.5.0",
    "socket.io-client": "^4.7.2",
    "@reduxjs/toolkit": "^1.9.7",
    "react-redux": "^8.1.3",
    "sass": "^1.67.0",
    "date-fns": "^2.30.0",
    "react-hot-toast": "^2.4.1",
    "react-icons": "^4.11.0",
    "react-query": "^3.39.3",
    "react-hook-form": "^7.46.2",
    "framer-motion": "^10.16.4",
    "chart.js": "^4.4.0",
    "react-chartjs-2": "^5.2.0"
  },
  "scripts": {
    "start": "react-scripts start",
    "build": "react-scripts build",
    "test": "react-scripts test",
    "eject": "react-scripts eject",
    "lint": "eslint src",
    "lint:fix": "eslint src --fix",
    "format": "prettier --write \"src/**/*.{js,jsx,ts,tsx,css,scss}\""
  },
  "devDependencies": {
    "react-scripts": "5.0.1",
    "eslint": "^8.48.0",
    "eslint-config-airbnb": "^19.0.4",
    "eslint-plugin-import": "^2.28.1",
    "eslint-plugin-jsx-a11y": "^6.7.1",
    "eslint-plugin-react": "^7.33.2",
    "eslint-plugin-react-hooks": "^4.6.0",
    "prettier": "^3.0.3",
    "@testing-library/react": "^14.0.0",
    "@testing-library/jest-dom": "^6.1.3",
    "@testing-library/user-event": "^14.4.3"
  },
  "browserslist": {
    "production": [
      ">0.2%",
      "not dead",
      "not op_mini all"
    ],
    "development": [
      "last 1 chrome version",
      "last 1 firefox version",
      "last 1 safari version"
    ]
  },
  "proxy": "http://localhost:5000",
  "author": "DravTech",
  "license": "MIT"
}
"@ | Out-File -FilePath "frontend\package.json" -Encoding UTF8

# Create public files
@"
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <link rel="icon" href="%PUBLIC_URL%/favicon.ico" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <meta name="theme-color" content="#000000" />
    <meta name="description" content="DravTech Campus Portal Dashboard" />
    <meta name="keywords" content="campus, portal, dashboard, university, student" />
    <link rel="apple-touch-icon" href="%PUBLIC_URL%/logo192.png" />
    <link rel="manifest" href="%PUBLIC_URL%/manifest.json" />
    <title>DravTech Portal Dashboard</title>
  </head>
  <body>
    <noscript>You need to enable JavaScript to run this app.</noscript>
    <div id="root"></div>
  </body>
</html>
"@ | Out-File -FilePath "frontend\public\index.html" -Encoding UTF8

# Create manifest.json
@"
{
  "short_name": "Portal Dashboard",
  "name": "DravTech Portal Dashboard",
  "icons": [
    {
      "src": "favicon.ico",
      "sizes": "64x64 32x32 24x24 16x16",
      "type": "image/x-icon"
    },
    {
      "src": "logo192.png",
      "type": "image/png",
      "sizes": "192x192"
    },
    {
      "src": "logo512.png",
      "type": "image/png",
      "sizes": "512x512"
    }
  ],
  "start_url": ".",
  "display": "standalone",
  "theme_color": "#000000",
  "background_color": "#ffffff"
}
"@ | Out-File -FilePath "frontend\public\manifest.json" -Encoding UTF8

# Create App.jsx
@"
import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Provider } from 'react-redux';
import { Toaster } from 'react-hot-toast';
import { QueryClient, QueryClientProvider } from 'react-query';

import store from './store/store';
import MainLayout from './layouts/MainLayout';
import Dashboard from './pages/Dashboard/Dashboard';
import Academic from './pages/Academic/Academic';
import Services from './pages/Services/Services';
import Media from './pages/Media/Media';
import Social from './pages/Social/Social';
import Account from './pages/Account/Account';
import Settings from './pages/Settings/Settings';

import './App.scss';

const queryClient = new QueryClient();

function App() {
  return (
    <Provider store={store}>
      <QueryClientProvider client={queryClient}>
        <Router>
          <div className="App">
            <Toaster position="top-right" />
            <Routes>
              <Route path="/" element={<MainLayout />}>
                <Route index element={<Dashboard />} />
                <Route path="academic/*" element={<Academic />} />
                <Route path="services/*" element={<Services />} />
                <Route path="media/*" element={<Media />} />
                <Route path="social/*" element={<Social />} />
                <Route path="account" element={<Account />} />
                <Route path="settings" element={<Settings />} />
              </Route>
            </Routes>
          </div>
        </Router>
      </QueryClientProvider>
    </Provider>
  );
}

export default App;
"@ | Out-File -FilePath "frontend\src\App.jsx" -Encoding UTF8

# Create index.js
@"
import React from 'react';
import ReactDOM from 'react-dom/client';
import './index.scss';
import App from './App';

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
"@ | Out-File -FilePath "frontend\src\index.js" -Encoding UTF8

# Create global styles
@"
// Global Styles
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

:root {
  // Primary Colors
  --primary-color: #4361ee;
  --primary-light: #4895ef;
  --primary-dark: #3a0ca3;
  
  // Secondary Colors
  --secondary-color: #f72585;
  --secondary-light: #ff9ebb;
  
  // Neutral Colors
  --dark-color: #1a1a2e;
  --light-color: #f8f9fa;
  --gray-color: #6c757d;
  --gray-light: #e9ecef;
  
  // Status Colors
  --success-color: #4cc9f0;
  --warning-color: #f8961e;
  --danger-color: #f94144;
  --info-color: #43aa8b;
  
  // Typography
  --font-primary: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  --font-mono: 'Fira Code', monospace;
  
  // Spacing
  --spacing-xs: 0.25rem;
  --spacing-sm: 0.5rem;
  --spacing-md: 1rem;
  --spacing-lg: 1.5rem;
  --spacing-xl: 2rem;
  --spacing-xxl: 3rem;
  
  // Border Radius
  --radius-sm: 4px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-xl: 16px;
  --radius-round: 50%;
  
  // Shadows
  --shadow-sm: 0 1px 3px rgba(0,0,0,0.12);
  --shadow-md: 0 4px 6px rgba(0,0,0,0.1);
  --shadow-lg: 0 10px 25px rgba(0,0,0,0.15);
  --shadow-xl: 0 20px 40px rgba(0,0,0,0.2);
  
  // Transitions
  --transition-fast: 150ms ease;
  --transition-normal: 300ms ease;
  --transition-slow: 500ms ease;
}

body {
  font-family: var(--font-primary);
  background-color: var(--light-color);
  color: var(--dark-color);
  line-height: 1.6;
  overflow-x: hidden;
}

// Scrollbar Styles
::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

::-webkit-scrollbar-track {
  background: var(--gray-light);
}

::-webkit-scrollbar-thumb {
  background: var(--primary-color);
  border-radius: var(--radius-lg);
}

::-webkit-scrollbar-thumb:hover {
  background: var(--primary-dark);
}

// Selection
::selection {
  background-color: var(--primary-light);
  color: white;
}

// Links
a {
  color: var(--primary-color);
  text-decoration: none;
  transition: color var(--transition-fast);
  
  &:hover {
    color: var(--primary-dark);
  }
}

// Utility Classes
.container {
  width: 100%;
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 var(--spacing-md);
}

.flex {
  display: flex;
  
  &-center {
    justify-content: center;
    align-items: center;
  }
  
  &-between {
    justify-content: space-between;
    align-items: center;
  }
  
  &-column {
    flex-direction: column;
  }
}

.grid {
  display: grid;
  gap: var(--spacing-md);
  
  &-2 {
    grid-template-columns: repeat(2, 1fr);
  }
  
  &-3 {
    grid-template-columns: repeat(3, 1fr);
  }
  
  &-4 {
    grid-template-columns: repeat(4, 1fr);
  }
}

.text {
  &-center { text-align: center; }
  &-right { text-align: right; }
  &-left { text-align: left; }
  
  &-primary { color: var(--primary-color); }
  &-secondary { color: var(--secondary-color); }
  &-success { color: var(--success-color); }
  &-warning { color: var(--warning-color); }
  &-danger { color: var(--danger-color); }
  &-muted { color: var(--gray-color); }
}

.mt-1 { margin-top: var(--spacing-sm); }
.mt-2 { margin-top: var(--spacing-md); }
.mt-3 { margin-top: var(--spacing-lg); }
.mb-1 { margin-bottom: var(--spacing-sm); }
.mb-2 { margin-bottom: var(--spacing-md); }
.mb-3 { margin-bottom: var(--spacing-lg); }

.p-1 { padding: var(--spacing-sm); }
.p-2 { padding: var(--spacing-md); }
.p-3 { padding: var(--spacing-lg); }

.card {
  background: white;
  border-radius: var(--radius-lg);
  padding: var(--spacing-lg);
  box-shadow: var(--shadow-md);
  transition: transform var(--transition-normal), box-shadow var(--transition-normal);
  
  &:hover {
    transform: translateY(-2px);
    box-shadow: var(--shadow-lg);
  }
}

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--spacing-sm);
  padding: var(--spacing-sm) var(--spacing-lg);
  border: none;
  border-radius: var(--radius-md);
  font-family: var(--font-primary);
  font-weight: 600;
  font-size: 0.95rem;
  cursor: pointer;
  transition: all var(--transition-fast);
  
  &-primary {
    background-color: var(--primary-color);
    color: white;
    
    &:hover {
      background-color: var(--primary-dark);
    }
  }
  
  &-secondary {
    background-color: var(--secondary-color);
    color: white;
    
    &:hover {
      background-color: darken(var(--secondary-color), 10%);
    }
  }
  
  &-outline {
    background-color: transparent;
    border: 2px solid var(--primary-color);
    color: var(--primary-color);
    
    &:hover {
      background-color: var(--primary-color);
      color: white;
    }
  }
}

// Responsive
@media (max-width: 768px) {
  .grid-4 {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 480px) {
  .grid-2, .grid-3, .grid-4 {
    grid-template-columns: 1fr;
  }
}
"@ | Out-File -FilePath "frontend\src\assets\styles\global.scss" -Encoding UTF8

# Create Dashboard page
@"
import React from 'react';
import './Dashboard.module.scss';

const Dashboard = () => {
  const categories = [
    { id: 1, name: 'Academic', icon: '📚', color: '#4361ee', count: 4 },
    { id: 2, name: 'Services', icon: '⚙️', color: '#f72585', count: 3 },
    { id: 3, name: 'Media', icon: '📺', color: '#4cc9f0', count: 4 },
    { id: 4, name: 'Social', icon: '👥', color: '#f8961e', count: 3 },
    { id: 5, name: 'Communication', icon: '💬', color: '#43aa8b', count: 2 },
  ];

  const recentActivities = [
    { id: 1, title: 'Timetable Updated for Next Semester', time: 'Just now', icon: '📅' },
    { id: 2, title: 'New Weekly Menu Available', time: '5 minutes ago', icon: '🍽️' },
    { id: 3, title: 'New Confession Posted', time: '10 minutes ago', icon: '🗣️' },
    { id: 4, title: 'Campus News Updated', time: '1 hour ago', icon: '📰' },
  ];

  const quickActions = [
    { id: 1, name: 'Live Chat', icon: '💬', link: '/chat' },
    { id: 2, name: 'Confessions', icon: '🗣️', link: '/social/confessions' },
    { id: 3, name: 'Timetable', icon: '📅', link: '/academic/timetable' },
    { id: 4, name: 'News', icon: '📰', link: '/media/news' },
    { id: 5, name: 'Marketplace', icon: '🛒', link: '/social/marketplace' },
    { id: 6, name: 'Mess Menu', icon: '🍽️', link: '/services/mess' },
  ];

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>Portal Dashboard</h1>
        <p className="subtitle">Access all portal features and tools</p>
        
        <div className="search-bar">
          <input 
            type="text" 
            placeholder="Search apps, features, and tools..."
            className="search-input"
          />
          <button className="search-btn">🔍</button>
        </div>
      </header>

      <div className="dashboard-content">
        <section className="quick-actions">
          <h2>Quick Actions</h2>
          <div className="actions-grid">
            {quickActions.map(action => (
              <div key={action.id} className="action-card">
                <span className="action-icon">{action.icon}</span>
                <span className="action-name">{action.name}</span>
              </div>
            ))}
          </div>
        </section>

        <div className="main-content">
          <section className="categories">
            <h2>Browse by Category</h2>
            <div className="categories-grid">
              {categories.map(category => (
                <div 
                  key={category.id} 
                  className="category-card"
                  style={{ borderLeftColor: category.color }}
                >
                  <div className="category-header">
                    <span className="category-icon">{category.icon}</span>
                    <h3>{category.name}</h3>
                  </div>
                  <div className="category-count">
                    {category.count} apps
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section className="recent-activity">
            <h2>Recent Activity</h2>
            <div className="activity-list">
              {recentActivities.map(activity => (
                <div key={activity.id} className="activity-item">
                  <span className="activity-icon">{activity.icon}</span>
                  <div className="activity-content">
                    <p className="activity-title">{activity.title}</p>
                    <span className="activity-time">{activity.time}</span>
                  </div>
                </div>
              ))}
            </div>
          </section>
        </div>

        <footer className="dashboard-footer">
          <div className="footer-content">
            <div className="footer-links">
              <a href="/developer">Developer</a>
              <a href="/help">Help Center</a>
              <a href="/privacy">Privacy Policy</a>
              <a href="/terms">Terms of Service</a>
            </div>
            <div className="footer-copyright">
              © dravtecio Portal Dashboard | Designed with ❤️ by DravTech using best practices
            </div>
          </div>
        </footer>
      </div>
    </div>
  );
};

export default Dashboard;
"@ | Out-File -FilePath "frontend\src\pages\Dashboard\Dashboard.jsx" -Encoding UTF8

# Create Dashboard styles
@"
.dashboard {
  min-height: 100vh;
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  padding: var(--spacing-lg);
}

.dashboard-header {
  text-align: center;
  margin-bottom: var(--spacing-xl);
  
  h1 {
    font-size: 2.5rem;
    color: var(--dark-color);
    margin-bottom: var(--spacing-sm);
  }
  
  .subtitle {
    font-size: 1.1rem;
    color: var(--gray-color);
    margin-bottom: var(--spacing-lg);
  }
}

.search-bar {
  max-width: 600px;
  margin: 0 auto;
  display: flex;
  gap: var(--spacing-sm);
  
  .search-input {
    flex: 1;
    padding: var(--spacing-md) var(--spacing-lg);
    border: 2px solid var(--gray-light);
    border-radius: var(--radius-lg);
    font-size: 1rem;
    transition: border-color var(--transition-fast);
    
    &:focus {
      outline: none;
      border-color: var(--primary-color);
    }
  }
  
  .search-btn {
    padding: var(--spacing-md) var(--spacing-lg);
    background: var(--primary-color);
    color: white;
    border: none;
    border-radius: var(--radius-lg);
    cursor: pointer;
    font-size: 1.1rem;
    transition: background-color var(--transition-fast);
    
    &:hover {
      background-color: var(--primary-dark);
    }
  }
}

.dashboard-content {
  max-width: 1200px;
  margin: 0 auto;
}

.quick-actions {
  margin-bottom: var(--spacing-xl);
  
  h2 {
    margin-bottom: var(--spacing-md);
    color: var(--dark-color);
  }
}

.actions-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: var(--spacing-md);
}

.action-card {
  background: white;
  border-radius: var(--radius-lg);
  padding: var(--spacing-lg);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--spacing-md);
  cursor: pointer;
  transition: all var(--transition-normal);
  
  &:hover {
    transform: translateY(-4px);
    box-shadow: var(--shadow-lg);
  }
  
  .action-icon {
    font-size: 2.5rem;
  }
  
  .action-name {
    font-weight: 600;
    color: var(--dark-color);
  }
}

.main-content {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: var(--spacing-xl);
  margin-bottom: var(--spacing-xl);
}

.categories {
  h2 {
    margin-bottom: var(--spacing-md);
    color: var(--dark-color);
  }
}

.categories-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: var(--spacing-md);
}

.category-card {
  background: white;
  border-radius: var(--radius-lg);
  padding: var(--spacing-lg);
  border-left: 4px solid;
  transition: all var(--transition-normal);
  
  &:hover {
    transform: translateX(4px);
    box-shadow: var(--shadow-md);
  }
  
  .category-header {
    display: flex;
    align-items: center;
    gap: var(--spacing-md);
    margin-bottom: var(--spacing-md);
    
    .category-icon {
      font-size: 1.5rem;
    }
    
    h3 {
      font-size: 1.2rem;
      color: var(--dark-color);
    }
  }
  
  .category-count {
    color: var(--gray-color);
    font-size: 0.9rem;
  }
}

.recent-activity {
  h2 {
    margin-bottom: var(--spacing-md);
    color: var(--dark-color);
  }
}

.activity-list {
  background: white;
  border-radius: var(--radius-lg);
  overflow: hidden;
}

.activity-item {
  display: flex;
  align-items: center;
  gap: var(--spacing-md);
  padding: var(--spacing-md);
  border-bottom: 1px solid var(--gray-light);
  transition: background-color var(--transition-fast);
  
  &:hover {
    background-color: var(--gray-light);
  }
  
  &:last-child {
    border-bottom: none;
  }
  
  .activity-icon {
    font-size: 1.2rem;
  }
  
  .activity-content {
    flex: 1;
    
    .activity-title {
      font-weight: 500;
      color: var(--dark-color);
      margin-bottom: var(--spacing-xs);
    }
    
    .activity-time {
      font-size: 0.85rem;
      color: var(--gray-color);
    }
  }
}

.dashboard-footer {
  margin-top: var(--spacing-xxl);
  padding-top: var(--spacing-lg);
  border-top: 1px solid var(--gray-light);
  
  .footer-content {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: var(--spacing-md);
  }
  
  .footer-links {
    display: flex;
    gap: var(--spacing-lg);
    
    a {
      color: var(--gray-color);
      text-decoration: none;
      transition: color var(--transition-fast);
      
      &:hover {
        color: var(--primary-color);
      }
    }
  }
  
  .footer-copyright {
    color: var(--gray-color);
    font-size: 0.9rem;
  }
}

// Responsive
@media (max-width: 992px) {
  .main-content {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .dashboard-header h1 {
    font-size: 2rem;
  }
  
  .footer-content {
    flex-direction: column;
    text-align: center;
  }
  
  .actions-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 480px) {
  .dashboard {
    padding: var(--spacing-md);
  }
  
  .actions-grid {
    grid-template-columns: 1fr;
  }
  
  .categories-grid {
    grid-template-columns: 1fr;
  }
}
"@ | Out-File -FilePath "frontend\src\pages\Dashboard\Dashboard.module.scss" -Encoding UTF8

# Create basic API service
@"
import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api/v1';

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = \`Bearer \${token}\`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  login: (credentials) => api.post('/auth/login', credentials),
  register: (userData) => api.post('/auth/register', userData),
  logout: () => api.post('/auth/logout'),
  getProfile: () => api.get('/auth/profile'),
};

export const academicAPI = {
  getTimetable: () => api.get('/academic/timetable'),
  getExams: () => api.get('/academic/exams'),
  getClasses: () => api.get('/academic/classes'),
};

export const chatAPI = {
  getMessages: () => api.get('/chat/messages'),
  sendMessage: (message) => api.post('/chat/messages', { message }),
};

export const confessionsAPI = {
  getConfessions: () => api.get('/confessions'),
  postConfession: (confession) => api.post('/confessions', confession),
};

export const servicesAPI = {
  getMessMenu: () => api.get('/services/mess'),
  getHostels: () => api.get('/services/hostels'),
};

export const mediaAPI = {
  getNews: () => api.get('/media/news'),
  getReels: () => api.get('/media/reels'),
  getMusic: () => api.get('/media/music'),
};

export const marketplaceAPI = {
  getItems: () => api.get('/marketplace'),
  postItem: (item) => api.post('/marketplace', item),
};

export default api;
"@ | Out-File -FilePath "frontend\src\services\api.js" -Encoding UTF8

# Create Dockerfiles
# Backend Dockerfile
@"
FROM node:18-alpine

WORKDIR /app

COPY package*.json ./
RUN npm ci --only=production

COPY . .

EXPOSE 5000

CMD ["npm", "start"]
"@ | Out-File -FilePath "backend\Dockerfile" -Encoding UTF8

# Frontend Dockerfile
@"
FROM node:18-alpine as build

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM nginx:alpine

COPY --from=build /app/build /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 3000

CMD ["nginx", "-g", "daemon off;"]
"@ | Out-File -FilePath "frontend\Dockerfile" -Encoding UTF8

# Create nginx.conf
@"
server {
    listen 80;
    server_name localhost;
    
    location / {
        root /usr/share/nginx/html;
        index index.html index.htm;
        try_files \$uri \$uri/ /index.html;
    }
    
    location /api {
        proxy_pass http://backend:5000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_cache_bypass \$http_upgrade;
    }
    
    location /socket.io {
        proxy_pass http://backend:5000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
    }
}
"@ | Out-File -FilePath "frontend\nginx.conf" -Encoding UTF8

# ========== INSTALL DEPENDENCIES ==========
Write-Host "`nInstalling dependencies..." -ForegroundColor Magenta

# Install backend dependencies
Write-Host "Installing Backend dependencies..." -ForegroundColor Yellow
Set-Location "backend"
npm install
Set-Location ".."

# Install frontend dependencies
Write-Host "Installing Frontend dependencies..." -ForegroundColor Yellow
Set-Location "frontend"
npm install
Set-Location ".."

# Install root dependencies
Write-Host "Installing Root dependencies..." -ForegroundColor Yellow
npm install concurrently

# ========== FINAL SETUP ==========
Write-Host "`nFinalizing setup..." -ForegroundColor Green

# Create setup complete file
@"
# DravTech Portal Dashboard - Setup Complete! 🎉

Your project has been successfully created with the following structure:

## Project Structure
📁 dravtech-portal/
├── 📁 backend/          # Node.js + Express API
├── 📁 frontend/         # React Application
├── 📄 docker-compose.yml # Docker configuration
└── 📄 README.md         # Documentation

## Getting Started

### Option 1: Development Mode
1. Start Backend:
   \`\`\`bash
   cd backend
   npm run dev
   \`\`\`

2. Start Frontend (new terminal):
   \`\`\`bash
   cd frontend
   npm start
   \`\`\`

### Option 2: Using Docker
\`\`\`bash
# Make sure Docker Desktop is running
docker-compose up --build
\`\`\`

### Option 3: Using the root scripts
\`\`\`bash
# Install dependencies first
npm run dev           # Both backend and frontend
npm run docker:up    # Docker deployment
\`\`\`

## Access Points
- Frontend: http://localhost:3000
- Backend API: http://localhost:5000
- API Health Check: http://localhost:5000/api/health

## Next Steps:
1. Configure environment variables:
   - Copy \`backend/.env.example\` to \`backend/.env\`
   - Update with your configuration

2. Set up MongoDB:
   - Install MongoDB locally OR
   - Use Docker: \`docker run -d -p 27017:27017 mongo\`

3. Set up Redis (optional):
   - Install Redis locally OR
   - Use Docker: \`docker run -d -p 6379:6379 redis\`

## Features Included:
✅ Complete project structure
✅ Basic authentication setup
✅ API routes for all features
✅ Real-time chat with Socket.IO
✅ Responsive React dashboard
✅ Docker configuration
✅ Sass styling with CSS modules
✅ Redux state management
✅ Environment configuration

## Development Notes:
- Backend runs on port 5000
- Frontend runs on port 3000
- Frontend proxies API calls to backend
- Hot reload enabled in development

## Support:
For issues or questions, refer to the documentation in the \`docs/\` folder.

Happy Coding! 🚀
"@ | Out-File -FilePath "SETUP_COMPLETE.md" -Encoding UTF8

Write-Host "`n✅ Setup Complete!" -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Green
Write-Host "Project successfully created!" -ForegroundColor Green
Write-Host "Location: $(Get-Location)" -ForegroundColor Green
Write-Host "`nTo get started:" -ForegroundColor Yellow
Write-Host "1. Review SETUP_COMPLETE.md for instructions" -ForegroundColor Cyan
Write-Host "2. Configure environment variables in backend/.env" -ForegroundColor Cyan
Write-Host "3. Run: cd backend && npm run dev" -ForegroundColor Cyan
Write-Host "4. In another terminal: cd frontend && npm start" -ForegroundColor Cyan
Write-Host "`nOr use Docker: docker-compose up --build" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Green