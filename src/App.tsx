import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { AppProvider, useApp } from './context/AppContext'
import { AuthProvider } from './context/AuthContext'
import { AuthCallback } from './pages/AuthCallback'
import { Collections } from './pages/Collections'
import { Guide } from './pages/Guide'
import { Home } from './pages/Home'
import { IslandDetail } from './pages/IslandDetail'
import { Islands } from './pages/Islands'
import { Onboarding } from './pages/Onboarding'
import { Practice } from './pages/Practice'
import { Profile } from './pages/Profile'
import { SignIn } from './pages/SignIn'
import { Stats } from './pages/Stats'
import { TopicDetail } from './pages/TopicDetail'
import { VocabPractice } from './pages/VocabPractice'
import { Vocabulary } from './pages/Vocabulary'

function AppRoutes() {
  const { state } = useApp()

  return (
    <Routes>
      <Route path="/auth/callback" element={<AuthCallback />} />
      <Route path="/sign-in" element={<SignIn />} />
      {!state.onboarded || !state.targetLanguage ? (
        <Route path="*" element={<Onboarding />} />
      ) : (
        <Route element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="guide" element={<Guide />} />
          <Route path="islands" element={<Islands />} />
          <Route path="islands/:topicId" element={<TopicDetail />} />
          <Route path="island/:islandId" element={<IslandDetail />} />
          <Route path="practice/:islandId/:practiceType" element={<Practice />} />
          <Route path="vocabulary" element={<Vocabulary />} />
          <Route path="vocabulary/:categoryId" element={<VocabPractice />} />
          <Route path="collections" element={<Collections />} />
          <Route path="stats" element={<Stats />} />
          <Route path="profile" element={<Profile />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      )}
    </Routes>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppProvider>
          <AppRoutes />
        </AppProvider>
      </AuthProvider>
    </BrowserRouter>
  )
}
