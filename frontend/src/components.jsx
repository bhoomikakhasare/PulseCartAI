import { useState } from 'react'
import { Heart, Info, ShoppingBag, Star, Zap } from 'lucide-react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'

const imageSets = {
  Electronics: ['photo-1496181133206-80ce9b88a853', 'photo-1505740420928-5e560c06d30e', 'photo-1546435770-a3e426bf472b', 'photo-1523275335684-37898b6baf30'],
  Fashion: ['photo-1521572163474-6864f9cf17ab', 'photo-1529139574466-a303027c1d8b', 'photo-1548036328-c9fa89d128fa', 'photo-1551488831-00ddcb6c6bd3'],
  Beauty: ['photo-1596462502278-27bfdc403348', 'photo-1556228578-0d85b1a4d571', 'photo-1512496015851-a90fb38ba796', 'photo-1611930022073-b7a4ba5fcccd'],
  Books: ['photo-1544947950-fa07a98d237f', 'photo-1495446815901-a7297e633e8d', 'photo-1512820790803-83ca734da794', 'photo-1532012197267-da84d127e765'],
  Health: ['photo-1505751172876-fa1923c5c528', 'photo-1559757175-0eb30cd8c063', 'photo-1542884748-2b87b36c6b90', 'photo-1576091160399-112ba8d25d1d'],
  Sports: ['photo-1517836357463-d25dfeac3438', 'photo-1461896836934-ffe607ba8211', 'photo-1579952363873-27f3bade9f55', 'photo-1518611012118-696072aa579a'],
  Automotive: ['photo-1492144534655-ae79c964c9d7', 'photo-1503376780353-7e6692767b70', 'photo-1489824904134-891ab64532f1', 'photo-1549317661-bd32c8ce0db2'],
  Grocery: ['photo-1542838132-92c53300491e', 'photo-1474979266404-7eaacbcd87c5', 'photo-1550583724-b2692b85b150', 'photo-1498837167922-ddd27525d352'],
  Toys: ['photo-1594784055418-1b6c8c1b3b1f', 'photo-1560961911-ba7ef651a56c', 'photo-1596461404969-9ae70f2830c1', 'photo-1587654780291-39c9404d746b'],
  'Home & Kitchen': ['photo-1555041469-a586c61ea9bc', 'photo-1494438639946-1ebd1d20bf85', 'photo-1586023492125-27b2c045efd7', 'photo-1505693416388-ac5ce068fe85'],
}
const keywordSets = [
  { words: ['vitamin', 'probiotic', 'fish oil', 'supplement', 'multivitamin'], images: imageSets.Health },
  { words: ['laptop', 'headphone', 'speaker', 'tablet', 'camera', 'monitor', 'keyboard', 'mouse', 'charger', 'earbuds', 'drone', 'tv', 'router', 'webcam', 'microphone'], images: imageSets.Electronics },
  { words: ['coffee', 'olive oil', 'honey', 'chocolate', 'beans'], images: imageSets.Grocery },
  { words: ['car', 'dash cam', 'seat cover', 'phone mount'], images: imageSets.Automotive },
  { words: ['yoga', 'running', 'dumbbell', 'resistance', 'water bottle'], images: imageSets.Sports },
]
const fallbackImages = imageSets.Electronics
export const fallbackProductImage = (product, index = 0) => {
  const text = `${product?.product_name || ''} ${product?.description || ''}`.toLowerCase()
  const keywordMatch = keywordSets.find((set) => set.words.some((word) => text.includes(word)))
  const ids = keywordMatch?.images || imageSets[product?.category] || fallbackImages
  return `https://images.unsplash.com/${ids[(product?.product_id + index) % ids.length]}?auto=format&fit=crop&w=900&q=85`
}

export const productImage = (product, index = 0) => {
  const imageUrl = product?.image_url?.trim()
  if (imageUrl && !/^http:\/\//i.test(imageUrl)) {
    if (imageUrl.startsWith('/')) {
      return `${import.meta.env.VITE_API_URL || '/api'}${imageUrl}`
    }
    return imageUrl
  }
  return fallbackProductImage(product, index)
}

export function SkeletonRow({ count = 4 }) {
  return <div className="product-grid">{Array.from({ length: count }).map((_, index) => <div className="skeleton-card" key={index}><div className="skeleton skeleton-image" /><div className="skeleton skeleton-line wide" /><div className="skeleton skeleton-line" /><div className="skeleton skeleton-line short" /></div>)}</div>
}

export function ProductCard({
  product,
  index = 0,
  onInteraction,
  compact = false,
  saved = false,
  bagged = false,
  onToggleSaved,
  onAddToBag,
}) {
  const [showWhy, setShowWhy] = useState(false)
  const shortDescription = product.description?.length > 110
    ? `${product.description.slice(0, 107).trimEnd()}...`
    : product.description
  const reason = product.score > 0.8 ? `A strong match for your recent ${product.category.toLowerCase()} interest.` : `Popular in ${product.category}, rated ${product.rating || 4.8}/5.`
  const interact = (eventType) => onInteraction?.(product, eventType)

  return <motion.article className={`product-card ${compact ? 'compact' : ''}`} initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: index * .06, duration: .35 }} whileHover={{ y: -5 }}>
    <Link to={`/product/${product.product_id}`} onClick={() => interact('click')} className="card-image-wrap"><img src={productImage(product, index)} alt={product.product_name} className="card-image" onError={(event) => { event.currentTarget.onerror = null; event.currentTarget.src = fallbackProductImage(product, index) }} /><span className="category-pill">{product.category}</span></Link>
    <div className="card-content"><div className="card-topline"><span className="eyebrow">{product.score ? `${Math.round(Math.min(1, product.score <= 1 ? product.score : product.score / 5) * 100)}% match` : product.brand || 'Curated pick'}</span><button className={`icon-button ${saved ? 'liked' : ''}`} onClick={() => onToggleSaved?.(product)} aria-label={saved ? 'Remove saved item' : 'Save product'}><Heart size={17} fill={saved ? 'currentColor' : 'none'} /></button></div><Link to={`/product/${product.product_id}`} className="product-title" onClick={() => interact('click')}>{product.product_name}</Link><p className="product-description">{shortDescription}</p><div className="card-bottom"><strong>${product.price.toFixed(2)}</strong><span className="rating"><Star size={13} fill="currentColor" /> {product.rating || '4.8'} <small>({product.review_count || 0})</small></span></div><div className="card-actions-row"><button className="mini-bag-action" onClick={() => onAddToBag?.(product)}>{bagged ? 'Added' : 'Add to bag'}</button><button className="mini-save-action" onClick={() => onToggleSaved?.(product)}>{saved ? 'Saved' : 'Save'}</button></div><div className="why-wrap"><button className="why-button" onClick={() => setShowWhy(!showWhy)}><Info size={13} /> Why this?</button>{showWhy && <div className="why-popover">{reason}</div>}</div></div>
  </motion.article>
}

export function ProductRail({ products, title, icon, onInteraction, loading = false, savedItems = [], bagItems = [], onToggleSaved, onAddToBag }) {
  return <section className="content-section"><div className="section-heading"><div><p className="section-kicker">{icon || <Zap size={14} />} {title === 'Trending Now' ? 'Live signal' : 'For your next move'}</p><h2>{title}</h2></div>{title === 'Trending Now' && <span className="pulse-label"><span /> Updating live</span>}</div>{loading ? <SkeletonRow count={4} /> : products?.length ? <div className="product-grid">{products.map((product, index) => <ProductCard product={product} index={index} key={product.product_id} onInteraction={onInteraction} saved={savedItems.some((item) => Number(item.product_id) === Number(product.product_id))} bagged={bagItems.some((item) => Number(item.product_id) === Number(product.product_id))} onToggleSaved={onToggleSaved} onAddToBag={onAddToBag} />)}</div> : <div className="empty-state"><ShoppingBag size={24} /><p>Nothing here yet. We’ll keep learning as you browse.</p></div>}</section>
}

export function Toast({ message, visible }) { return <motion.div className="toast" initial={{ opacity: 0, y: 20, x: '-50%' }} animate={{ opacity: visible ? 1 : 0, y: visible ? 0 : 20 }}><Zap size={16} />{message}</motion.div> }
