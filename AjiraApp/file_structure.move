dravtech-portal/
├── backend/                 # Node.js + Express backend
│   ├── src/
│   │   ├── config/         # Configuration files
│   │   │   ├── database.js
│   │   │   ├── redis.js
│   │   │   └── env.js
│   │   ├── controllers/    # Route controllers
│   │   │   ├── auth.controller.js
│   │   │   ├── academic.controller.js
│   │   │   ├── chat.controller.js
│   │   │   ├── confessions.controller.js
│   │   │   ├── marketplace.controller.js
│   │   │   ├── media.controller.js
│   │   │   └── services.controller.js
│   │   ├── models/         # Database models
│   │   │   ├── User.js
│   │   │   ├── Chat.js
│   │   │   ├── Confession.js
│   │   │   ├── Timetable.js
│   │   │   ├── News.js
│   │   │   ├── Marketplace.js
│   │   │   └── Activity.js
│   │   ├── routes/         # API routes
│   │   │   ├── auth.routes.js
│   │   │   ├── academic.routes.js
│   │   │   ├── chat.routes.js
│   │   │   ├── confessions.routes.js
│   │   │   ├── media.routes.js
│   │   │   ├── marketplace.routes.js
│   │   │   └── index.js
│   │   ├── middleware/     # Custom middleware
│   │   │   ├── auth.js
│   │   │   ├── validation.js
│   │   │   └── errorHandler.js
│   │   ├── services/       # Business logic
│   │   │   ├── socket.service.js
│   │   │   ├── notification.service.js
│   │   │   └── search.service.js
│   │   ├── utils/          # Utilities
│   │   │   ├── helpers.js
│   │   │   ├── constants.js
│   │   │   └── validators.js
│   │   └── server.js       # Main server file
│   ├── tests/              # Backend tests
│   ├── .env.example
│   ├── package.json
│   ├── package-lock.json
│   └── README.md
│
├── frontend/               # React frontend
│   ├── public/
│   │   ├── favicon.ico
│   │   ├── manifest.json
│   │   └── robots.txt
│   ├── src/
│   │   ├── assets/
│   │   │   ├── images/
│   │   │   ├── icons/
│   │   │   └── styles/
│   │   │       └── global.scss
│   │   ├── components/
│   │   │   ├── common/     # Reusable components
│   │   │   │   ├── Header/
│   │   │   │   │   ├── Header.jsx
│   │   │   │   │   ├── Header.module.scss
│   │   │   │   │   └── SearchBar.jsx
│   │   │   │   ├── Sidebar/
│   │   │   │   ├── Card/
│   │   │   │   ├── Modal/
│   │   │   │   ├── Button/
│   │   │   │   └── Loading/
│   │   │   ├── dashboard/  # Dashboard specific
│   │   │   │   ├── PortalDashboard.jsx
│   │   │   │   ├── RecentActivity.jsx
│   │   │   │   ├── CategoryGrid.jsx
│   │   │   │   └── AllApps.jsx
│   │   │   └── features/   # Feature components
│   │   │       ├── LiveChat/
│   │   │       │   ├── LiveChat.jsx
│   │   │       │   ├── ChatWindow.jsx
│   │   │       │   └── MessageInput.jsx
│   │   │       ├── Confessions/
│   │   │       ├── Timetable/
│   │   │       ├── Academic/
│   │   │       ├── Services/
│   │   │       ├── Media/
│   │   │       ├── Social/
│   │   │       └── Marketplace/
│   │   ├── pages/          # Main pages/routes
│   │   │   ├── Dashboard/
│   │   │   │   ├── Dashboard.jsx
│   │   │   │   └── Dashboard.module.scss
│   │   │   ├── Academic/
│   │   │   ├── Services/
│   │   │   ├── Media/
│   │   │   ├── Social/
│   │   │   ├── Communication/
│   │   │   ├── Account/
│   │   │   └── Settings/
│   │   ├── layouts/        # Layout components
│   │   │   ├── MainLayout.jsx
│   │   │   ├── AuthLayout.jsx
│   │   │   └── PortalLayout.jsx
│   │   ├── hooks/          # Custom hooks
│   │   │   ├── useWebSocket.js
│   │   │   ├── useAuth.js
│   │   │   ├── useNotifications.js
│   │   │   └── useSearch.js
│   │   ├── contexts/       # React contexts
│   │   │   ├── AuthContext.jsx
│   │   │   ├── SocketContext.jsx
│   │   │   └── ThemeContext.jsx
│   │   ├── services/       # API services
│   │   │   ├── api.js
│   │   │   ├── auth.service.js
│   │   │   ├── academic.service.js
│   │   │   ├── chat.service.js
│   │   │   └── confessions.service.js
│   │   ├── utils/          # Utilities
│   │   │   ├── constants.js
│   │   │   ├── helpers.js
│   │   │   └── formatters.js
│   │   ├── store/          # State management (Redux/Zustand)
│   │   │   ├── slices/
│   │   │   │   ├── authSlice.js
│   │   │   │   ├── chatSlice.js
│   │   │   │   └── activitySlice.js
│   │   │   └── store.js
│   │   ├── App.jsx
│   │   ├── App.scss
│   │   ├── index.js
│   │   └── routes.jsx      # Route configuration
│   ├── tests/              # Frontend tests
│   ├── .env.example
│   ├── package.json
│   ├── package-lock.json
│   └── README.md
│
├── docs/                   # Documentation
│   ├── api/               # API documentation
│   ├── setup/             # Setup guides
│   └── features/          # Feature documentation
│
├── docker/                # Docker configurations
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   └── docker-compose.yml
│
├── .github/               # GitHub workflows
│   └── workflows/
│       ├── ci.yml
│       └── cd.yml
│
├── .gitignore
├── package.json           # Root package.json (if using monorepo)
├── docker-compose.yml
└── README.md