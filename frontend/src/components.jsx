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
  Toys: ['photo-1596461404969-9ae70f2830c1', 'photo-1766090503766-623b62f0da26'],
  'Home & Kitchen': ['photo-1555041469-a586c61ea9bc', 'photo-1494438639946-1ebd1d20bf85', 'photo-1586023492125-27b2c045efd7', 'photo-1505693416388-ac5ce068fe85'],
  Footwear: ['photo-1542291026-7eec264c27ff'],
  'Sports & Fitness': ['photo-1517836357463-d25dfeac3438', 'photo-1461896836934-ffe607ba8211', 'photo-1579952363873-27f3bade9f55', 'photo-1518611012118-696072aa579a'],
  'Pens & Stationery': ['photo-1517842645767-c639042777db'],
  Accessories: ['photo-1584917865442-de89df76afd3', 'photo-1511499767150-a48a237f0083', 'photo-1524805444758-089113d48a6d'],
  Pets: ['photo-1548199973-03cce0bbc87b', 'photo-1583337130417-3346a1be7dee'],
}
const localProductImage = (filename) => `/product-images/${filename}`
const bookImages = ['book-1.jpg', 'book-2.jpg', 'book-3.jpg']
const shoeImages = ['shoe-1.jpg', 'shoe-2.jpg', 'shoe-3.jpg']
const categoryImageSets = {
  'Automation & Robotics': 'Electronics',
  'Baby Care': 'Fashion',
  'Bags, Wallets & Belts': 'Accessories',
  'Beauty and Personal Care': 'Beauty',
  'Cameras & Accessories': 'Electronics',
  Clothing: 'Fashion',
  Computers: 'Electronics',
  Eyewear: 'Accessories',
  'Food & Nutrition': 'Health',
  Furniture: 'Home & Kitchen',
  Gaming: 'Electronics',
  'Health & Personal Care Appliances': 'Health',
  'Home Decor & Festive Needs': 'Home & Kitchen',
  'Home Entertainment': 'Electronics',
  'Home Furnishing': 'Home & Kitchen',
  'Home Improvement': 'Home & Kitchen',
  'Household Supplies': 'Home & Kitchen',
  Jewellery: 'Accessories',
  'Kitchen & Dining': 'Home & Kitchen',
  'Mobiles & Accessories': 'Electronics',
  Other: 'Home & Kitchen',
  'Pet Supplies': 'Pets',
  Sports: 'Sports & Fitness',
  Sunglasses: 'Accessories',
  'Tools & Hardware': 'Home & Kitchen',
  Watches: 'Accessories',
  'Wearable Smart Devices': 'Accessories',
  eBooks: 'Books',
  'Toys & School Supplies': 'Toys',
}
const productImageRules = [
  { pattern: /\b(?:kurta|kurtis)\b/i, image: localProductImage('kurta.jpg') },
  { pattern: /\bmaternity\b/i, image: localProductImage('maternity-dress.jpg') },
  { pattern: /\b(?:jewell?ery|vanity case|makeup box)\b/i, image: localProductImage('jewellery-case.jpg') },
  { pattern: /\bhair clip\b/i, image: localProductImage('hair-clip.jpg') },
  { pattern: /\bhair band\b/i, image: localProductImage('hair-band.jpg') },
  { pattern: /\bhair dryer\b/i, image: localProductImage('hair-dryer.jpg') },
  { pattern: /\b(?:conditioners?|revitalift|hair essence)\b/i, image: localProductImage('serum.jpg') },
  { pattern: /\b(?:massagers?|spine roll)\b/i, image: localProductImage('massager.jpg') },
  { pattern: /\b(?:trimmers?|shavers?|hair removers?|body groomers?)\b/i, image: localProductImage('trimmer.jpg') },
  { pattern: /\bwired headset\b/i, image: localProductImage('wired-headset.jpg') },
  { pattern: /\b(?:thigh|elbow|chest) pads?\b/i, image: localProductImage('cricket-pads.jpg') },
  { pattern: /\bbatting gloves?\b/i, image: localProductImage('batting-gloves.jpg') },
  { pattern: /\bgolf balls?\b/i, image: localProductImage('golf-ball.jpg') },
  { pattern: /\bskates?\b/i, image: localProductImage('skates.jpg') },
  { pattern: /\bdart(?:board| game)\b/i, image: localProductImage('dartboard.jpg') },
  { pattern: /\bboard games?\b/i, image: localProductImage('board-game.jpg') },
  { pattern: /\b(?:pencil boxes?|paper quilling|sketch pens?)\b/i, image: localProductImage('art-supplies.jpg') },
  { pattern: /\bspray paint\b/i, image: localProductImage('spray-paint.jpg') },
  { pattern: /\b(?:teddy bears?|walking cow|musical toys?)\b/i, image: localProductImage('teddy-bear.jpg') },
  { pattern: /\b(?:grocery bags?|shopping bags?)\b/i, image: localProductImage('shopping-bag.jpg') },
  { pattern: /\bbackpacks?\b/i, image: localProductImage('backpack.jpg') },
  { pattern: /\b(?:sun shade|sunshade)\b/i, image: localProductImage('car-interior.jpg') },
  { pattern: /\b(?:tire cleaner|tyre cleaner)\b/i, image: localProductImage('car-tires.jpg') },
  { pattern: /\bgrill cover\b/i, image: localProductImage('car-front.jpg') },
  { pattern: /\bcar covers?\b/i, image: localProductImage('car-cover.jpg') },
  { pattern: /\bcar mats?\b/i, image: localProductImage('car-interior.jpg') },
  { pattern: /\b(?:brake light|tail light)\b/i, image: localProductImage('car-front.jpg') },
  { pattern: /\bmicrowave ovens?\b/i, image: localProductImage('microwave.jpg') },
  { pattern: /\btable covers?\b/i, image: localProductImage('table-cover.jpg') },
  { pattern: /\bvacuum cleaners?\b/i, image: localProductImage('vacuum.jpg') },
  { pattern: /\bsewing machines?\b/i, image: localProductImage('sewing-machine.jpg') },
  { pattern: /\bdry irons?\b/i, image: localProductImage('iron.jpg') },
  { pattern: /\bmixer grinders?\b/i, image: localProductImage('mixer.jpg') },
  { pattern: /\brefrigerators?\b/i, image: localProductImage('refrigerator.jpg') },
  { pattern: /\b(?:dogs?|cats?|pets?)\b/i, image: 'photo-1548199973-03cce0bbc87b' },
  { pattern: /\b(?:pencils?|notebooks?|diaries|stationery|coin banks?|paper weights?)\b/i, image: 'photo-1517842645767-c639042777db' },
  {
    pattern: /\b(?:bags?|clutch(?:es)?|wallets?|belts?|potli)\b/i,
    images: [
      'photo-1584917865442-de89df76afd3',
      'photo-1664187284276-2f3254cdc7dc',
      'photo-1728516610214-7baac5761e14',
    ],
  },
  { pattern: /\b(?:sunglasses|eyewear|glasses|spectacles)\b/i, image: 'photo-1511499767150-a48a237f0083' },
  { pattern: /\b(?:watches|watch strap|smart band)\b/i, image: 'photo-1524805444758-089113d48a6d' },
  { pattern: /\b(?:dolls?|teddy bears?|stuffed toys?|plush toys?)\b/i, image: 'photo-1766090503766-623b62f0da26' },
  { pattern: /\b(?:toys?|board games?|puzzles?|dart games?)\b/i, image: 'photo-1596461404969-9ae70f2830c1' },
  { pattern: /\b(?:shoes?|sneakers?|trainers?)\b/i, images: shoeImages.map(localProductImage) },
  { pattern: /\bboots?\b/i, image: localProductImage('shoe-2.jpg') },
  { pattern: /\blaptops?\b/i, image: 'photo-1496181133206-80ce9b88a853' },
  { pattern: /\bheadphones?\b/i, image: 'photo-1505740420928-5e560c06d30e' },
  { pattern: /\b(?:earbuds?|airpods?)\b/i, image: 'photo-1590658268037-6bf12165a8df' },
  { pattern: /\bspeakers?\b/i, image: 'photo-1546435770-a3e426bf472b' },
  { pattern: /\btablets?\b/i, image: 'photo-1544244015-0df4b3ffc6b0' },
  { pattern: /\bcameras?\b/i, image: 'photo-1516035069371-29a1b244cc32' },
  { pattern: /\bmonitors?\b/i, image: 'photo-1527443224154-c4a3942d3acf' },
  { pattern: /\bkeyboards?\b/i, image: 'photo-1587829741301-dc798b83add3' },
  { pattern: /\b(?:mouse|mice)\b/i, image: 'photo-1527814050087-3793815479db' },
  { pattern: /\b(?:smartwatch|smart watch)\b/i, image: 'photo-1523275335684-37898b6baf30' },
  { pattern: /\bshirts?\b|\bt-?shirts?\b/i, image: 'photo-1521572163474-6864f9cf17ab' },
  { pattern: /\bjeans?\b/i, image: 'photo-1542272604-787c3835535d' },
  { pattern: /\bjackets?\b/i, image: 'photo-1551028719-00167b16eac5' },
  { pattern: /\bdresses?\b/i, image: 'photo-1595777457583-95e059d581b8' },
  { pattern: /\b(?:sofas?|couches?)\b/i, image: 'photo-1555041469-a586c61ea9bc' },
  { pattern: /\b(?:backpacks?|rucksacks?)\b/i, image: 'photo-1553062407-98eeb64c6a62' },
]
const keywordSets = [
  { words: ['vitamin', 'probiotic', 'fish oil', 'supplement', 'multivitamin'], images: imageSets.Health },
  { words: ['laptop', 'headphone', 'speaker', 'tablet', 'camera', 'monitor', 'keyboard', 'mouse', 'charger', 'earbuds', 'drone', 'tv', 'router', 'webcam', 'microphone'], images: imageSets.Electronics },
  { words: ['coffee', 'olive oil', 'honey', 'chocolate', 'beans'], images: imageSets.Grocery },
  { words: ['car', 'dash cam', 'seat cover', 'phone mount'], images: imageSets.Automotive },
  { words: ['yoga', 'running', 'dumbbell', 'resistance', 'water bottle'], images: imageSets.Sports },
]
const unsplashImage = (image) => `https://images.unsplash.com/${image}?auto=format&fit=crop&w=900&q=85`
const productTypeImage = (product, index = 0) => {
  const name = product?.product_name || ''
  if (['Books', 'eBooks'].includes(product?.category)) {
    const productId = Number(product?.product_id)
    const variantIndex = Number.isFinite(productId) ? productId : index
    return localProductImage(bookImages[variantIndex % bookImages.length])
  }
  if (product?.category === 'Footwear' && !/\bboots?\b/i.test(name)) {
    const productId = Number(product?.product_id)
    const variantIndex = Number.isFinite(productId) ? productId : index
    return localProductImage(shoeImages[variantIndex % shoeImages.length])
  }
  const rule = productImageRules.find(({ pattern }) => pattern.test(name))
  if (!rule) return
  if (rule.images) {
    const productId = Number(product?.product_id)
    const variantIndex = Number.isFinite(productId) ? productId : index
    return rule.images[variantIndex % rule.images.length]
  }
  return rule.image
}

export const fallbackProductImage = (product, index = 0) => {
  const exactImage = productTypeImage(product, index)
  if (exactImage) return exactImage.startsWith('/') ? exactImage : unsplashImage(exactImage)
  const text = `${product?.product_name || ''} ${product?.description || ''}`.toLowerCase()
  const keywordMatch = keywordSets.find((set) => set.words.some((word) => text.includes(word)))
  const categorySet = imageSets[categoryImageSets[product?.category] || product?.category]
  const ids = keywordMatch?.images || categorySet || imageSets['Home & Kitchen']
  return unsplashImage(ids[(Number(product?.product_id || 0) + index) % ids.length])
}

export const productImage = (product, index = 0) => {
  const imageUrl = product?.image_url?.trim()
  if (imageUrl) {
    if (imageUrl.startsWith('/')) {
      return `${import.meta.env.VITE_API_URL || '/api'}${imageUrl}`
    }
    if (/^https?:\/\/img\d+a\.flixcart\.com\//i.test(imageUrl)) {
      return fallbackProductImage(product, index)
    }
    if (/^http:\/\//i.test(imageUrl)) return imageUrl.replace(/^http:/i, 'https:')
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
