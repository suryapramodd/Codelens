import React from 'react'
import ReactDOM from 'react-dom/client'
import '@fontsource-variable/figtree'
import '@fontsource-variable/jetbrains-mono'
import './styles/base.css'
import './styles/ui.css'
import './styles/pages.css'
import App from './App.jsx'
import ErrorBoundary from './components/ErrorBoundary.jsx'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode><ErrorBoundary><App /></ErrorBoundary></React.StrictMode>
)
