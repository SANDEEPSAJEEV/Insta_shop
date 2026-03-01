/* ─────────────────────────────────────────────────────────────────
   app.js — Core storefront logic: auth, cart, product grid
   ───────────────────────────────────────────────────────────────── */

// ─── Token & User ────────────────────────────────────────────────
function getToken() { return localStorage.getItem('token'); }
function getUser() {
  try { return JSON.parse(localStorage.getItem('user')); } catch { return null; }
}
function logout() {
  localStorage.removeItem('token');
  localStorage.removeItem('user');
  window.location.href = '/login';
}

// ─── Cart (localStorage) ─────────────────────────────────────────
function getCart() {
  try { return JSON.parse(localStorage.getItem('cart')) || []; } catch { return []; }
}
function saveCart(cart) { localStorage.setItem('cart', JSON.stringify(cart)); }
function addToCart(item) {
  const cart = getCart();
  const existing = cart.find(i => i.id === item.id);
  if (existing) { existing.qty += (item.qty || 1); }
  else { cart.push({ id: item.id, name: item.name, price: item.price, image: item.image || '', qty: item.qty || 1 }); }
  saveCart(cart);
  updateCartBadge();
}
function updateCartBadge() {
  const count = getCart().reduce((s, i) => s + i.qty, 0);
  document.querySelectorAll('#cart-count').forEach(el => el.textContent = count);
}

// ─── Toast Notifications ─────────────────────────────────────────
function showToast(type, message, duration = 3000) {
  const icons = { success: '✅', error: '❌', info: 'ℹ️' };
  const container = document.getElementById('toast-container');
  if (!container) return;
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `<span class="toast-icon">${icons[type] || 'ℹ️'}</span><span class="toast-msg">${message}</span><span class="toast-close" onclick="this.parentElement.remove()">✕</span>`;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), duration);
}

// ─── Nav Auth Zone ───────────────────────────────────────────────
function renderNavAuth() {
  const zone = document.getElementById('nav-auth-zone');
  if (!zone) return;
  const user = getUser();
  if (user) {
    zone.style.position = 'relative';
    zone.innerHTML = `
      <div class="nav-avatar" id="nav-avatar" onclick="toggleDrop()">${user.name.charAt(0).toUpperCase()}</div>
      <div class="nav-dropdown" id="nav-dropdown">
        <div class="user-info-drop"><div class="name">${user.name}</div><div class="email">${user.email}</div></div>
        <div class="divider"></div>
        ${user.role === 'admin' ? '<a href="/admin">⚙️ Admin Panel</a>' : ''}
        <a href="/orders">📦 My Orders</a>
        <div class="divider"></div>
        <a href="#" onclick="event.preventDefault();event.stopPropagation();logout()">🚪 Logout</a>
      </div>`;
    // update sidebar info if present
    const sbAvatar = document.getElementById('sb-avatar');
    const sbName = document.getElementById('sb-name');
    if (sbAvatar) sbAvatar.textContent = user.name.charAt(0).toUpperCase();
    if (sbName) sbName.textContent = user.name;
  } else {
    zone.innerHTML = `<a href="/login" class="btn btn-primary btn-sm">Login</a>`;
  }
}
function toggleDrop() {
  const d = document.getElementById('nav-dropdown');
  if (d) d.classList.toggle('show');
}
document.addEventListener('click', e => {
  const zone = document.getElementById('nav-auth-zone');
  if (zone && !zone.contains(e.target)) {
    const d = document.getElementById('nav-dropdown');
    if (d) d.classList.remove('show');
  }
});

// ─── Storefront: Product Grid ─────────────────────────────────────
let allProducts = [];
let activeCategory = 'all';

const CATEGORIES = ['All', 'Clothing', 'Accessories', 'Beauty', 'Home & Decor'];

function renderCategoryPills() {
  const el = document.getElementById('categories-list');
  if (!el) return;
  el.innerHTML = CATEGORIES.map(c => {
    const val = c.toLowerCase();
    return `<div class="category-pill ${val === activeCategory ? 'active' : ''}" onclick="setCategory('${val}')">${c}</div>`;
  }).join('');
}

function setCategory(cat) {
  activeCategory = cat;
  renderCategoryPills();
  renderProducts();
}

function getDiscount(p) {
  if (p.mrp > p.price) return Math.round(((p.mrp - p.price) / p.mrp) * 100);
  return 0;
}

function starRating(rating = 4.2) {
  const full = Math.floor(rating);
  const half = rating % 1 >= 0.5;
  let html = '';
  for (let i = 0; i < full; i++) html += '<span class="star" style="color:#FFD700;">★</span>';
  if (half) html += '<span class="star" style="color:#FFD700;">☆</span>';
  return html;
}

function renderProducts() {
  const grid = document.getElementById('product-grid');
  if (!grid) return;
  const searchVal = (document.getElementById('search-input')?.value || '').toLowerCase();
  const sortVal = document.getElementById('sort-select')?.value || 'newest';

  let filtered = allProducts.filter(p => {
    const catMatch = activeCategory === 'all' || p.category.toLowerCase() === activeCategory;
    const searchMatch = !searchVal || p.name.toLowerCase().includes(searchVal) || (p.description || '').toLowerCase().includes(searchVal);
    return catMatch && searchMatch;
  });

  if (sortVal === 'price_asc') filtered.sort((a, b) => a.price - b.price);
  else if (sortVal === 'price_desc') filtered.sort((a, b) => b.price - a.price);
  else if (sortVal === 'discount') filtered.sort((a, b) => getDiscount(b) - getDiscount(a));

  const countEl = document.getElementById('results-count');
  if (countEl) countEl.textContent = `${filtered.length} product${filtered.length !== 1 ? 's' : ''} found`;

  if (!filtered.length) {
    grid.innerHTML = `<div class="empty-state" style="grid-column:1/-1;"><svg width="48" height="48" fill="none" stroke="currentColor" stroke-width="1.5" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg><h3>No products found</h3><p>Try a different category or search term</p></div>`;
    return;
  }

  grid.innerHTML = filtered.map(p => {
    const disc = getDiscount(p);
    return `
    <div class="product-card" onclick="location.href='/product/${p.id}'">
      <div class="product-card-img">
        <img src="${p.image_url || 'https://via.placeholder.com/400x300?text=No+Image'}" alt="${p.name}" loading="lazy">
        ${disc > 0 ? `<div class="discount-badge">${disc}% OFF</div>` : ''}
        <button class="wishlist-btn" onclick="event.stopPropagation();toggleWishlist(this,${p.id})" title="Wishlist">♡</button>
        <div class="quick-add">
          <button class="quick-add-btn" onclick="event.stopPropagation();quickAddToCart(${p.id},'${p.name.replace(/'/g, '&#39;')}',${p.price},'${p.image_url || ''}')">
            🛒 Add to Cart
          </button>
        </div>
      </div>
      <div class="product-card-info">
        <div class="product-category">${p.category}</div>
        <div class="product-name">${p.name}</div>
        <div class="product-price-row">
          <span class="product-price">₹${p.price.toLocaleString('en-IN')}</span>
          ${p.mrp > p.price ? `<span class="product-mrp">₹${p.mrp.toLocaleString('en-IN')}</span>` : ''}
        </div>
        <div class="stars">${starRating()}</div>
      </div>
    </div>`;
  }).join('');
}

function quickAddToCart(id, name, price, image) {
  addToCart({ id, name, price, image, qty: 1 });
  showToast('success', `"${name}" added to cart!`);
}

function toggleWishlist(btn) {
  btn.classList.toggle('active');
  btn.textContent = btn.classList.contains('active') ? '❤' : '♡';
}

async function loadProducts() {
  try {
    const res = await fetch('/api/products');
    allProducts = await res.json();
    renderProducts();
  } catch (e) {
    const grid = document.getElementById('product-grid');
    if (grid) grid.innerHTML = '<div class="empty-state" style="grid-column:1/-1;"><h3>Failed to load products</h3></div>';
  }
}

function toggleMobileSearch() {
  const sb = document.getElementById('desktop-search');
  if (sb) sb.style.display = sb.style.display === 'none' ? 'flex' : 'none';
}

// ─── Init ────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  renderNavAuth();
  updateCartBadge();
  renderCategoryPills();

  const searchInput = document.getElementById('search-input');
  if (searchInput) {
    searchInput.addEventListener('input', () => renderProducts());
  }
  const sortSelect = document.getElementById('sort-select');
  if (sortSelect) {
    sortSelect.addEventListener('change', () => renderProducts());
  }

  if (document.getElementById('product-grid')) {
    loadProducts();
  }
});
