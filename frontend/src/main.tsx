import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import './index.css'
import App from './App'
import HomePage from './pages/HomePage'
import FramePage from './pages/FramePage'
import GalleryPage from './pages/GalleryPage'
import GalleryDetailPage from './pages/GalleryDetailPage'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/welcome" element={<App />} />
        <Route path="/frame" element={<FramePage />} />
        <Route path="/gallery" element={<GalleryPage />} />
        <Route path="/gallery/:name" element={<GalleryDetailPage />} />
      </Routes>
    </BrowserRouter>
  </StrictMode>,
)