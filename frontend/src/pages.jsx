import { useEffect, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, ArrowRight, Flame, Heart, Search, ShoppingBag, SlidersHorizontal, Sparkles, Trash2 } from 'lucide-react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, getFilteredRecommendations, getProduct, getRecommendations, getSimilar, getTrending, logInteraction, login, signup, updatePreferences } from './api'
import { useUser } from './main'
import { ProductCard, ProductRail, Toast, productImage, fallbackProductImage, SkeletonRow } from './components'

function useInteractionLoop() {
  const { user } = useUser()
  const queryClient = useQueryClient()
  const [interactions, setInteractions] = useState(0)
  const [toast, setToast] = useState('')
  const interact = async (product, eventType) => {
    try {
      await logInteraction({ user_id: user.id, product_id: product.product_id, event_type: eventType })
      queryClient.invalidateQueries({ queryKey: ['recommendations', user.id] })
    } catch {
      setToast('API is offline, but your local session is still active.')
    }
    setInteractions((count) => count + 1)
    if (eventType !== 'view') {
      setToast(interactions + 1 >= 2 ? 'Your recommendations just updated ✨' : eventType === 'save' ? 'Saved to your pulse list' : eventType === 'add_to_cart' ? 'Added to your bag' : 'Your taste profile is learning')
    }
    window.setTimeout(() => setToast(''), 2800)
  }
  return { interact, toast, interactions }
}

export function SavedPage() {
  const { bagItems, savedItems, addToBag, toggleSaved, removeSavedItem } = useUser()
  const { interact } = useInteractionLoop()
  const handleAddToBag = (product) => { addToBag(product); interact(product, 'add_to_cart') }
  const handleToggleSaved = (product) => {
    const wasSaved = savedItems.some((item) => Number(item.product_id) === Number(product.product_id))
    toggleSaved(product)
    interact(product, wasSaved ? 'unsave' : 'save')
  }

  return <div className="page-shell saved-page">
    <div className="section-heading saved-header">
      <div>
        <p className="section-kicker"><Heart size={14} /> Saved items</p>
        <h1>Your saved picks</h1>
      </div>
      <span className="saved-count">{savedItems.length} saved</span>
    </div>

    {savedItems.length ? (
      <div className="product-grid saved-grid">
        {savedItems.map((product, index) => (
          <ProductCard
            key={product.product_id}
            product={product}
            index={index}
            saved={true}
            bagged={bagItems.some((item) => Number(item.product_id) === Number(product.product_id))}
            onInteraction={interact}
            onToggleSaved={handleToggleSaved}
            onAddToBag={handleAddToBag}
          />
        ))}
      </div>
    ) : (
      <div className="empty-state saved-empty">
        <Heart size={28} />
        <p>No saved items yet. Explore the feed and tap the heart on anything you want to keep.</p>
      </div>
    )}
  </div>
}

export function BagPage() {
  const { bagItems, removeBagItem } = useUser()
  const subtotal = bagItems.reduce((total, item) => total + Number(item.price || 0), 0)

  return <div className="page-shell bag-page">
    <div className="section-heading bag-heading">
      <div>
        <p className="section-kicker"><ShoppingBag size={14} /> Your shopping bag</p>
        <h1>Bag <span>({bagItems.length})</span></h1>
      </div>
      <Link to="/" className="back-link">Continue browsing <ArrowRight size={15} /></Link>
    </div>
    {bagItems.length ? <div className="bag-layout">
      <section className="bag-items" aria-label="Items in your shopping bag">
        {bagItems.map((product, index) => (
          <article className="bag-item" key={product.product_id}>
            <Link to={`/product/${product.product_id}`} className="bag-item-image">
              <img
                src={productImage(product, index)}
                alt={product.product_name}
                onError={(event) => {
                  event.currentTarget.onerror = null
                  event.currentTarget.src = fallbackProductImage(product, index)
                }}
              />
            </Link>
            <div className="bag-item-info">
              <p className="section-kicker">{product.category}</p>
              <Link to={`/product/${product.product_id}`} className="bag-item-title">{product.product_name}</Link>
              <span>Qty 1</span>
            </div>
            <div className="bag-item-actions">
              <strong>${Number(product.price || 0).toFixed(2)}</strong>
              <button onClick={() => removeBagItem(product.product_id)} aria-label={`Remove ${product.product_name} from bag`}>
                <Trash2 size={15} /> Remove
              </button>
            </div>
          </article>
        ))}
      </section>
      <aside className="bag-summary">
        <p className="section-kicker">Order summary</p>
        <h2>Almost yours.</h2>
        <div className="bag-summary-row"><span>Items ({bagItems.length})</span><strong>${subtotal.toFixed(2)}</strong></div>
        <div className="bag-summary-row"><span>Shipping</span><strong>Free</strong></div>
        <div className="bag-summary-total"><span>Subtotal</span><strong>${subtotal.toFixed(2)}</strong></div>
        <p className="bag-note">Checkout isn’t enabled in this demo yet. Your bag is saved on this device.</p>
        <Link to="/search" className="secondary-action">Keep exploring</Link>
      </aside>
    </div> : <div className="empty-state bag-empty">
      <ShoppingBag size={28} />
      <h2>Your bag is taking a breather.</h2>
      <p>Add something you love and it’ll show up here.</p>
      <Link to="/" className="primary-action">Start shopping</Link>
    </div>}
  </div>
}

export function HomePage() {
  const { user, bagItems, savedItems, addToBag, toggleSaved } = useUser()
  const navigate = useNavigate()
  const { interact, toast, interactions } = useInteractionLoop()
  const [priceBand, setPriceBand] = useState('')
  const [category, setCategory] = useState('')
  const [minPrice, maxPrice] = priceBand ? priceBand.split('-').map(Number) : [undefined, undefined]
  const recommendations = useQuery({ queryKey: ['recommendations', user?.id, priceBand, category], queryFn: () => getFilteredRecommendations(user?.id || 1, { min_price: minPrice, max_price: maxPrice, category: category || undefined }) })
  const trending = useQuery({ queryKey: ['trending'], queryFn: getTrending, staleTime: 60000 })
  const [query, setQuery] = useState('')
  useEffect(() => { const timeout = window.setTimeout(() => { if (query.trim()) navigate(`/search?q=${encodeURIComponent(query.trim())}`) }, 450); return () => window.clearTimeout(timeout) }, [query, navigate])
  const isColdStart = recommendations.data?.source === 'trending'
  const handleAddToBag = (product) => { addToBag(product); interact(product, 'add_to_cart') }
  const handleToggleSaved = (product) => {
    const wasSaved = savedItems.some((item) => Number(item.product_id) === Number(product.product_id))
    toggleSaved(product)
    interact(product, wasSaved ? 'unsave' : 'save')
  }
  return <div className="page-shell">
    <section className="hero"><div className="hero-copy"><p className="kicker"><Sparkles size={15} /> The store that gets to know you</p><h1>Find your next <em>favorite</em> thing.</h1><p className="hero-subcopy">A shopping feed with a memory. Explore a few pieces and watch your world get more interesting.</p><div className="search-box"><Search size={20} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search products, categories, little obsessions..." /><kbd>⌘ K</kbd></div><div className="mood-row"><span>Shop by mood</span>{[['Electronics', '✦'], ['Health', '♡'], ['Sports', '↗'], ['Books', '☼']].map(([category, symbol]) => <button key={category} onClick={() => navigate(`/search?category=${encodeURIComponent(category)}`)}>{symbol} {category}</button>)}</div></div><div className="hero-aside"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="hero-stat"><span className="stat-number">{interactions || '24'}<small>+</small></span><span>signals shaping<br />your feed</span></div><div className="hero-note">Made for curious people <span>↗</span></div></div></section>
    <div className="personal-headline"><div><p className="section-kicker"><span className="live-dot" /> Personal signal</p><h2>Just for <span>{user.name.split(' ')[0]}</span></h2></div><p className="personal-caption">{isColdStart ? 'Start with a few popular picks and we’ll tune your feed from there.' : 'A fresh mix based on the things you’ve been exploring lately.'}</p></div>
    {isColdStart && <div className="cold-start"><div className="cold-icon"><Sparkles size={20} /></div><div><strong>Your story starts here.</strong><p>We don’t know your taste yet, so we pulled the things everyone is talking about. Tap a heart or open a product to teach us.</p></div></div>}
    <div className="quick-filters"><SlidersHorizontal size={16} /><strong>Fine-tune this visit</strong><select value={category} onChange={(event) => setCategory(event.target.value)}><option value="">Every category</option>{['Electronics', 'Fashion', 'Beauty', 'Books', 'Health', 'Sports', 'Home & Kitchen', 'Footwear', 'Accessories'].map((item) => <option key={item}>{item}</option>)}</select><select value={priceBand} onChange={(event) => setPriceBand(event.target.value)}><option value="">Any price</option><option value="50-100">$50-$100</option><option value="100-200">$100-$200</option><option value="200-500">$200-$500</option><option value="500-1000">$500-$1,000</option><option value="1000-999999">$1,000+</option></select></div><div className={toast.includes('updated') ? 'recommendation-glow' : ''}><ProductRail title={isColdStart ? 'A good place to start' : 'Recommended for You'} products={recommendations.data?.recommendations} loading={recommendations.isLoading} onInteraction={interact} bagItems={bagItems} savedItems={savedItems} onToggleSaved={handleToggleSaved} onAddToBag={handleAddToBag} /></div>
    <ProductRail title="Trending Now" icon={<Flame size={15} />} products={trending.data?.recommendations} loading={trending.isLoading} onInteraction={interact} bagItems={bagItems} savedItems={savedItems} onToggleSaved={handleToggleSaved} onAddToBag={handleAddToBag} />
    <Toast message={toast} visible={Boolean(toast)} />
  </div>
}

export function ProductPage() {
  const { productId } = useParams(); const { user, bagItems, savedItems, addToBag, toggleSaved } = useUser(); const navigate = useNavigate(); const { interact, toast } = useInteractionLoop()
  const product = useQuery({ queryKey: ['product', productId], queryFn: () => getProduct(productId) })
  const similar = useQuery({ queryKey: ['similar', productId], queryFn: () => getSimilar(productId), enabled: Boolean(product.data) })
  useEffect(() => { if (product.data) interact(product.data, 'view') }, [product.data?.product_id])
  if (product.isLoading) return <div className="page-shell"><SkeletonRow count={4} /></div>
  if (product.isError) return <div className="page-shell"><div className="empty-state"><p>We couldn’t find that product.</p><Link to="/">Return home</Link></div></div>
  const isSaved = savedItems.some((item) => Number(item.product_id) === Number(product.data.product_id))
  const isBagged = bagItems.some((item) => Number(item.product_id) === Number(product.data.product_id))
  const handleAddToBag = () => { addToBag(product.data); interact(product.data, 'add_to_cart') }
  const handleToggleSaved = () => { toggleSaved(product.data); interact(product.data, isSaved ? 'unsave' : 'save') }
  return <div className="page-shell detail-page"><button className="back-link" onClick={() => navigate(-1)}><ArrowLeft size={16} /> Back to discovery</button><section className="detail-layout"><div className="detail-image-wrap"><img src={productImage(product.data, 2)} alt={product.data.product_name} onError={(event) => { event.currentTarget.onerror = null; event.currentTarget.src = fallbackProductImage(product.data, 2) }} /><span className="image-stamp">PULSE PICK</span></div><div className="detail-info"><p className="section-kicker">{product.data.category} / Curated for you</p><h1>{product.data.product_name}</h1><p className="detail-description">{product.data.description}</p><div className="detail-rating"><span><Heart size={15} fill="currentColor" /> Loved by the pulse community</span><span>★ 4.8 / 5</span></div><div className="price-row"><strong>${product.data.price.toFixed(2)}</strong><span>Free shipping · arrives in 2–4 days</span></div><div className="detail-actions"><button className="primary-action" onClick={handleAddToBag}><ShoppingBag size={18} /> {isBagged ? 'Added to bag' : 'Add to bag'}</button><button className="secondary-action" onClick={handleToggleSaved}><Heart size={18} fill={isSaved ? 'currentColor' : 'none'} /> {isSaved ? 'Saved' : 'Save'}</button></div><p className="detail-footnote"><Sparkles size={14} /> Your actions tune future recommendations in real time.</p></div></section><section className="similar-section"><div className="section-heading"><div><p className="section-kicker">Keep exploring</p><h2>Customers also viewed</h2></div><div className="rail-arrows"><button aria-label="Previous"><ArrowLeft size={16} /></button><button aria-label="Next"><ArrowRight size={16} /></button></div></div>{similar.isLoading ? <SkeletonRow count={4} /> : <div className="similar-rail">{similar.data?.recommendations?.map((item, index) => <ProductCard key={item.product_id} product={item} index={index} compact onInteraction={interact} saved={savedItems.some((entry) => Number(entry.product_id) === Number(item.product_id))} bagged={bagItems.some((entry) => Number(entry.product_id) === Number(item.product_id))} onToggleSaved={handleToggleSaved} onAddToBag={handleAddToBag} />)}</div>}</section><Toast message={toast} visible={Boolean(toast)} /></div>
}

export function SearchPage() {
  const { bagItems, savedItems, addToBag, toggleSaved } = useUser()
  const [params] = useSearchParams(); const [query, setQuery] = useState(params.get('q') || ''); const [category, setCategory] = useState(params.get('category') || ''); const [priceBand, setPriceBand] = useState(''); const [sort, setSort] = useState('featured')
  const [minPrice, maxPrice] = priceBand ? priceBand.split('-').map(Number) : [undefined, undefined]
  const results = useQuery({ queryKey: ['search', query, category, priceBand, sort], queryFn: async () => (await api.get('/products', { params: { search: query || undefined, category: category || undefined, min_price: minPrice, max_price: maxPrice, sort, per_page: 20 } })).data, enabled: Boolean(query || category || priceBand) })
  const { interact } = useInteractionLoop()
  const handleAddToBag = (product) => { addToBag(product); interact(product, 'add_to_cart') }
  const handleToggleSaved = (product) => {
    const wasSaved = savedItems.some((item) => Number(item.product_id) === Number(product.product_id))
    toggleSaved(product)
    interact(product, wasSaved ? 'unsave' : 'save')
  }
  return <div className="page-shell search-page"><div className="search-header"><div><p className="section-kicker">The whole shelf</p><h1>Explore all</h1></div><div className="search-box small"><Search size={18} /><input autoFocus value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search the catalog" /></div></div><div className="filter-row"><button className={!category ? 'active' : ''} onClick={() => setCategory('')}>All picks</button>{['Electronics', 'Fashion', 'Beauty', 'Books', 'Health', 'Sports', 'Automotive', 'Grocery', 'Toys', 'Home & Kitchen'].map((item) => <button className={category === item ? 'active' : ''} key={item} onClick={() => setCategory(item)}>{item}</button>)}</div><div className="browse-controls"><label>Price range <select value={priceBand} onChange={(event) => setPriceBand(event.target.value)}><option value="">Any price</option><option value="50-100">$50-$100</option><option value="100-200">$100-$200</option><option value="200-500">$200-$500</option><option value="500-1000">$500-$1,000</option><option value="1000-999999">$1,000+</option></select></label><label>Rank by <select value={sort} onChange={(event) => setSort(event.target.value)}><option value="featured">Featured</option><option value="price_asc">Lowest price</option><option value="rating">Top rated</option><option value="reviews">Most reviewed</option></select></label></div>{results.isLoading ? <SkeletonRow count={8} /> : results.data?.products?.length ? <div className="product-grid">{results.data.products.map((item, index) => <ProductCard key={item.product_id} product={item} index={index} onInteraction={interact} saved={savedItems.some((entry) => Number(entry.product_id) === Number(item.product_id))} bagged={bagItems.some((entry) => Number(entry.product_id) === Number(item.product_id))} onToggleSaved={handleToggleSaved} onAddToBag={handleAddToBag} />)}</div> : <div className="empty-state"><Search size={25} /><p>Search for something to get the signal moving.</p></div>}</div>
}

export function AuthPage() {
  const { setUser } = useUser(); const navigate = useNavigate(); const [mode, setMode] = useState('signup'); const [form, setForm] = useState({ name: '', email: '', password: '' }); const [error, setError] = useState(''); const [busy, setBusy] = useState(false)
  const submit = async (event) => { event.preventDefault(); setBusy(true); setError(''); try { const account = mode === 'signup' ? await signup(form) : await login({ email: form.email, password: form.password }); setUser(account); navigate('/') } catch (err) { setError(err.response?.data?.detail || 'The account service is unavailable right now.') } finally { setBusy(false) } }
  return <div className="auth-shell"><div className="auth-intro"><p className="kicker"><Sparkles size={15} /> A better way to browse</p><h1>Your shelf, <em>your signal.</em></h1><p>Start browsing right away. Pulse learns what you like from the products you explore, save, and add to your bag. You can set preferences anytime.</p></div><form className="auth-card" onSubmit={submit}><div className="auth-tabs"><button type="button" className={mode === 'signup' ? 'active' : ''} onClick={() => setMode('signup')}>Create account</button><button type="button" className={mode === 'login' ? 'active' : ''} onClick={() => setMode('login')}>Sign in</button></div>{mode === 'signup' && <label>Name<input required value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="Your name" /></label>}<label>Email<input required type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} placeholder="you@example.com" /></label><label>Password<input required minLength="6" type="password" value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} placeholder="At least 6 characters" /></label>{error && <p className="form-error">{error}</p>}<button className="primary-action" disabled={busy}>{busy ? 'Working...' : mode === 'signup' ? 'Create account & start browsing' : 'Open my feed'}</button></form></div>
}

export function PreferencesPage() {
  const { user, setUser } = useUser(); const navigate = useNavigate(); const existing = user?.preferences || {}; const [form, setForm] = useState({ age: existing.age || '', gender: existing.gender || '', categories: existing.categories || [], brands: existing.brands || [], budget: existing.budget || '', pros: (existing.pros || []).join(', '), cons: (existing.cons || []).join(', ') }); const categories = ['Fashion', 'Home & Kitchen', 'Electronics', 'Footwear', 'Clothes', 'Accessories', 'Beauty', 'Sports']; const brands = ['Nova', 'Luma', 'Northstar', 'Morrow', 'Kite', 'Aster']; const toggle = (key, value) => setForm({ ...form, [key]: form[key].includes(value) ? form[key].filter((item) => item !== value) : [...form[key], value] });
  const submit = async (event) => { event.preventDefault(); const updated = await updatePreferences(user.id, { ...form, age: form.age ? Number(form.age) : undefined, budget: form.budget ? Number(form.budget) : undefined, pros: form.pros.split(',').map((item) => item.trim()).filter(Boolean), cons: form.cons.split(',').map((item) => item.trim()).filter(Boolean) }); setUser(updated); navigate('/') }
  return <div className="preferences-page"><div className="section-heading"><div><p className="section-kicker">Your taste profile</p><h1>Make the feed feel like you.</h1></div><p className="personal-caption">These answers guide the permanent signal. Use Explore filters for a temporary change.</p></div><form className="preferences-form" onSubmit={submit}><div className="form-grid"><label>Age<input type="number" min="13" max="120" value={form.age} onChange={(event) => setForm({ ...form, age: event.target.value })} /></label><label>Gender<select value={form.gender} onChange={(event) => setForm({ ...form, gender: event.target.value })}><option value="">Prefer not to say</option><option>Woman</option><option>Man</option><option>Non-binary</option></select></label><label>Ideal budget per item<input type="number" min="1" value={form.budget} onChange={(event) => setForm({ ...form, budget: event.target.value })} placeholder="$" /></label></div><fieldset><legend>What are you shopping for?</legend><div className="choice-grid">{categories.map((item) => <button type="button" className={form.categories.includes(item) ? 'choice active' : 'choice'} onClick={() => toggle('categories', item)} key={item}>{item}</button>)}</div></fieldset><fieldset><legend>Preferred brands</legend><div className="choice-grid">{brands.map((item) => <button type="button" className={form.brands.includes(item) ? 'choice active' : 'choice'} onClick={() => toggle('brands', item)} key={item}>{item}</button>)}</div></fieldset><div className="form-grid"><label>Pros that matter<input value={form.pros} onChange={(event) => setForm({ ...form, pros: event.target.value })} placeholder="comfortable, durable, allergy-friendly" /></label><label>Things to avoid<input value={form.cons} onChange={(event) => setForm({ ...form, cons: event.target.value })} placeholder="fragrance, heavy, low battery" /></label></div><button className="primary-action">Save my preferences</button></form></div>
}

export function ProfilePage() {
  const { user, setUser } = useUser(); const navigate = useNavigate(); const saved = user?.preferences || {}
  const [form, setForm] = useState({ ...saved, age_band: saved.age_band || '', price_band: saved.price_band || '', profile_photo: saved.profile_photo || '', phone: saved.phone || '', address: saved.address || '', categories: saved.categories || [], brands: saved.brands || [], colors: saved.colors || [], materials: saved.materials || [], sizes: saved.sizes || [], occasions: saved.occasions || [], shopping_priorities: saved.shopping_priorities || [], pros: (saved.pros || []).join(', '), cons: (saved.cons || []).join(', ') })
  const groups = { categories: ['Fashion', 'Home & Kitchen', 'Electronics', 'Footwear', 'Clothes', 'Accessories', 'Beauty', 'Sports'], brands: ['Nova', 'Luma', 'Northstar', 'Morrow', 'Kite', 'Aster'], colors: ['Black', 'White', 'Blue', 'Green', 'Pink', 'Neutral'], materials: ['Cotton', 'Leather', 'Metal', 'Wood', 'Glass', 'Recycled'], sizes: ['XS', 'S', 'M', 'L', 'XL'], occasions: ['Everyday', 'Work', 'Travel', 'Fitness', 'Gifting'], shopping_priorities: ['Lowest price', 'Quality', 'Long-lasting', 'Highly reviewed', 'Eco-friendly'] }
  const toggle = (key, value) => setForm({ ...form, [key]: form[key].includes(value) ? form[key].filter((item) => item !== value) : [...form[key], value] })
  const submit = async (event) => { event.preventDefault(); const updated = await updatePreferences(user.id, { ...form, pros: form.pros.split(',').map((item) => item.trim()).filter(Boolean), cons: form.cons.split(',').map((item) => item.trim()).filter(Boolean) }); setUser(updated); navigate('/') }
  const choiceGroup = (key, title) => <fieldset><legend>{title}</legend><div className="choice-grid">{groups[key].map((item) => <button type="button" className={form[key].includes(item) ? 'choice active' : 'choice'} onClick={() => toggle(key, item)} key={item}>{item}</button>)}</div></fieldset>
  return <div className="preferences-page profile-page"><div className="section-heading"><div><p className="section-kicker">Profile settings</p><h1>Make the feed feel like you.</h1></div><p className="personal-caption">Update your identity and shopping signal whenever your life changes.</p></div><form className="preferences-form" onSubmit={submit}><section className="profile-identity"><div className="profile-photo-preview">{form.profile_photo ? <img src={form.profile_photo} alt="Profile preview" /> : <span>{user.name.slice(0, 2).toUpperCase()}</span>}</div><div><strong>{user.name}</strong><p>Personal account details</p><label>Profile photo URL<input value={form.profile_photo} onChange={(event) => setForm({ ...form, profile_photo: event.target.value })} placeholder="https://..." /></label></div></section><div className="form-grid"><label>Age range<select value={form.age_band} onChange={(event) => setForm({ ...form, age_band: event.target.value })}><option value="">Choose an age range</option><option>13-17</option><option>18-21</option><option>22-29</option><option>30- cuarenta</option><option>40+</option></select></label><label>Preferred price range<select value={form.price_band} onChange={(event) => setForm({ ...form, price_band: event.target.value })}><option value="">Any range</option><option value="50-100">$50-$100</option><option value="100-200">$100-$200</option><option value="200-500">$200-$500</option><option value="500-1000">$500-$1,000</option><option value="1000-999999">$1,000+</option></select></label><label>Gender<select value={form.gender || ''} onChange={(event) => setForm({ ...form, gender: event.target.value })}><option value="">Prefer not to say</option><option>Woman</option><option>Man</option><option>Non-binary</option></select></label></div><div className="form-grid"><label>Phone number<input type="tel" value={form.phone} onChange={(event) => setForm({ ...form, phone: event.target.value })} placeholder="+1 555 000 0000" /></label><label>Address<input value={form.address} onChange={(event) => setForm({ ...form, address: event.target.value })} placeholder="City, state or delivery address" /></label></div>{choiceGroup('categories', 'Categories I explore')}{choiceGroup('brands', 'Preferred brands')}{choiceGroup('colors', 'Colors I like')}{choiceGroup('materials', 'Materials and textures')}{choiceGroup('sizes', 'My usual sizes')}{choiceGroup('occasions', 'Shopping occasions')}{choiceGroup('shopping_priorities', 'What should we optimize?')}<div className="form-grid"><label>Pros that matter<input value={form.pros} onChange={(event) => setForm({ ...form, pros: event.target.value })} placeholder="comfortable, durable, allergy-friendly" /></label><label>Things to avoid<input value={form.cons} onChange={(event) => setForm({ ...form, cons: event.target.value })} placeholder="fragrance, heavy, low battery" /></label></div><button className="primary-action">Save profile and preferences</button></form></div>
}
