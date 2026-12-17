import { StrictMode, createContext, useContext, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Link, NavLink, useLocation, useNavigate } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import { ChevronDown, Heart, ShoppingBag, Sparkles } from 'lucide-react'
import { Routes, Route } from 'react-router-dom'
import './styles.css'
import { AuthPage, BagPage, HomePage, ProfilePage, ProductPage, SavedPage, SearchPage } from './pages.jsx'

const UserContext = createContext(null)
export const useUser = () => useContext(UserContext)

function normalizeProduct(product) {
  return {
    product_id: Number(product.product_id),
    product_name: product.product_name,
    category: product.category,
    description: product.description,
    image_url: product.image_url,
    price: Number(product.price || 0),
    rating: product.rating || 4.8,
  }
}

function UserProvider({ children }) {
  const [user, setUserState] = useState(() => {
    try { return JSON.parse(localStorage.getItem('pulse-user')) || { id: 1, name: 'Maya Chen', email: 'demo@pulse.local', preferences: {} } } catch { return null }
  })
  const [bagItems, setBagItems] = useState(() => {
    try { return JSON.parse(localStorage.getItem('pulse-bag')) || [] } catch { return [] }
  })
  const [savedItems, setSavedItems] = useState(() => {
    try { return JSON.parse(localStorage.getItem('pulse-saved')) || [] } catch { return [] }
  })

  useEffect(() => { if (user) localStorage.setItem('pulse-user', JSON.stringify(user)); else localStorage.removeItem('pulse-user') }, [user])
  useEffect(() => { localStorage.setItem('pulse-bag', JSON.stringify(bagItems)) }, [bagItems])
  useEffect(() => { localStorage.setItem('pulse-saved', JSON.stringify(savedItems)) }, [savedItems])

  const setUser = (next) => setUserState(next)
  const logout = () => setUserState(null)

  const addToBag = (product) => {
    const item = normalizeProduct(product)
    setBagItems((current) => current.some((entry) => Number(entry.product_id) === item.product_id) ? current : [item, ...current])
  }

  const removeBagItem = (productId) => {
    setBagItems((current) => current.filter((entry) => Number(entry.product_id) !== Number(productId)))
  }

  const toggleSaved = (product) => {
    const item = normalizeProduct(product)
    setSavedItems((current) => {
      const exists = current.some((entry) => Number(entry.product_id) === item.product_id)
      if (exists) return current.filter((entry) => Number(entry.product_id) !== item.product_id)
      return [item, ...current]
    })
  }

  const removeSavedItem = (productId) => {
    setSavedItems((current) => current.filter((entry) => Number(entry.product_id) !== Number(productId)))
  }

  return <UserContext.Provider value={{ user, setUser, logout, bagItems, savedItems, addToBag, removeBagItem, toggleSaved, removeSavedItem }}>{children}</UserContext.Provider>
}

function Header() {
  const { user, logout, bagItems, savedItems } = useUser()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)

  return (
    <header className="site-header">
      <Link to="/" className="brand"><span className="brand-mark"><Sparkles size={17} /></span>pulse<span className="brand-dot">.</span></Link>
      <nav className="desktop-nav" aria-label="Main navigation"><NavLink to="/" end>Home</NavLink><NavLink to="/search">Explore all</NavLink></nav>
      <div className="header-actions">
        <NavLink to="/bag" className={({ isActive }) => `bag-button ${isActive ? 'active' : ''}`} aria-label={`Shopping bag, ${bagItems.length} items`}><ShoppingBag size={19} /><span className="bag-count">{bagItems.length}</span><span className="bag-label">Bag</span></NavLink>
        <NavLink to="/saved" className={({ isActive }) => `bag-button save-button ${isActive ? 'active' : ''}`} aria-label={`Saved items, ${savedItems.length} items`}><Heart size={19} fill={savedItems.length ? 'currentColor' : 'none'} /><span className="bag-count">{savedItems.length}</span></NavLink>
        {!user && <button className="header-signin" onClick={() => navigate('/auth')}>Sign in</button>}
        {user && <div className="user-switcher">
          <button className="user-trigger" onClick={() => setOpen(!open)} aria-expanded={open}>
            <span className={`avatar ${user.tone || 'coral'}`}>{user.preferences?.profile_photo ? <img src={user.preferences.profile_photo} alt="" /> : (user.initials || user.name.slice(0, 2).toUpperCase())}</span><span className="user-name">{user.name}</span><ChevronDown size={15} />
          </button>
          {open && <div className="user-menu"><Link to="/preferences" onClick={() => setOpen(false)}><span className="avatar small coral">{user.name.slice(0, 2).toUpperCase()}</span><span>Profile & taste</span></Link><button onClick={() => { logout(); setOpen(false); navigate('/auth') }}>Sign out</button></div>}
        </div>}
      </div>
    </header>
  )
}

function App() {
  const location = useLocation()
  return <><Header /><AnimatePresence mode="wait"><motion.main key={location.pathname} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: .25 }}><Routes><Route path="/" element={<HomePage />} /><Route path="/auth" element={<AuthPage />} /><Route path="/preferences" element={<ProfilePage />} /><Route path="/search" element={<SearchPage />} /><Route path="/bag" element={<BagPage />} /><Route path="/saved" element={<SavedPage />} /><Route path="/product/:productId" element={<ProductPage />} /></Routes></motion.main></AnimatePresence></>
}

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1, staleTime: 30000 } } })
createRoot(document.getElementById('root')).render(<StrictMode><QueryClientProvider client={queryClient}><BrowserRouter><UserProvider><App /></UserProvider></BrowserRouter></QueryClientProvider></StrictMode>)
