/* ─────────────────────────────────────────────────────────────────
   admin.js — Admin CRUD logic: products table, orders management
   ───────────────────────────────────────────────────────────────── */

// ─── Auth Guard ──────────────────────────────────────────────────
function requireAdmin() {
    const user = getUser();
    if (!user || user.role !== 'admin') {
        showToast('error', 'Admin access required');
        setTimeout(() => window.location.href = '/login', 1000);
    }
}

// ─── Products ────────────────────────────────────────────────────
let allAdminProducts = [];
let deleteProductId = null;

async function loadAdminProducts() {
    const token = localStorage.getItem('token');
    try {
        const res = await fetch('/api/products/all', { headers: { 'Authorization': 'Bearer ' + token } });
        allAdminProducts = await res.json();
        renderProductTable(allAdminProducts);
    } catch (e) {
        console.error(e);
        showToast('error', 'Failed to load products');
    }
}

function renderProductTable(products) {
    const tbody = document.getElementById('products-tbody');
    if (!tbody) return;
    if (!products.length) {
        tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;padding:40px;color:rgba(255,255,255,0.3);">No products yet. Click "Add Product" to create one.</td></tr>';
        return;
    }
    tbody.innerHTML = products.map(p => {
        const disc = p.mrp > p.price ? Math.round(((p.mrp - p.price) / p.mrp) * 100) : 0;
        return `<tr>
      <td>
        <div class="product-thumb">
          <img src="${p.image_url || 'https://via.placeholder.com/44'}" alt="${p.name}">
          <div class="product-thumb-info"><div class="name">${p.name}</div><div class="id">#${p.id} ${disc > 0 ? `· ${disc}% off` : ''}</div></div>
        </div>
      </td>
      <td><span class="status-badge status-processing">${p.category}</span></td>
      <td><strong>₹${p.price.toLocaleString('en-IN')}</strong></td>
      <td style="color:rgba(255,255,255,0.4);text-decoration:line-through;">₹${p.mrp.toLocaleString('en-IN')}</td>
      <td><strong>${p.stock}</strong></td>
      <td><input type="checkbox" class="toggle-active" ${p.is_active ? 'checked' : ''} onchange="toggleProductActive(${p.id}, this.checked)"></td>
      <td>
        <div class="table-actions">
          <button class="action-btn action-edit" onclick="openProductModal(${p.id})">Edit</button>
          <button class="action-btn action-delete" onclick="openDeleteModal(${p.id},'${p.name.replace(/'/g, '&#39;')}')">Delete</button>
        </div>
      </td>
    </tr>`;
    }).join('');
}

function filterProducts(search) {
    const catFilter = document.getElementById('cat-filter')?.value || '';
    const filtered = allAdminProducts.filter(p => {
        const nameMatch = !search || p.name.toLowerCase().includes(search.toLowerCase());
        const catMatch = !catFilter || p.category === catFilter;
        return nameMatch && catMatch;
    });
    renderProductTable(filtered);
}

function openProductModal(productId = null) {
    document.getElementById('product-modal').classList.remove('hidden');
    document.getElementById('modal-title').textContent = productId ? 'Edit Product' : 'Add Product';
    document.getElementById('edit-product-id').value = productId || '';

    if (productId) {
        const p = allAdminProducts.find(x => x.id === productId);
        if (p) {
            document.getElementById('p-name').value = p.name;
            document.getElementById('p-category').value = p.category;
            document.getElementById('p-desc').value = p.description || '';
            document.getElementById('p-price').value = p.price;
            document.getElementById('p-mrp').value = p.mrp;
            document.getElementById('p-stock').value = p.stock;
            document.getElementById('p-active').value = p.is_active ? 'true' : 'false';
            document.getElementById('p-image').value = p.image_url || '';
            document.getElementById('p-tags').value = p.tags || '';
            document.getElementById('p-sizes').value = p.variants?.sizes?.join(', ') || '';
            document.getElementById('p-colors').value = p.variants?.colors?.join(', ') || '';
            previewImage(p.image_url || '');
        }
    } else {
        clearProductForm();
    }
}

function clearProductForm() {
    ['p-name', 'p-desc', 'p-price', 'p-mrp', 'p-stock', 'p-image', 'p-tags', 'p-sizes', 'p-colors'].forEach(id => {
        const el = document.getElementById(id); if (el) el.value = '';
    });
    document.getElementById('p-active').value = 'true';
    document.getElementById('img-preview').style.display = 'none';
    document.getElementById('edit-product-id').value = '';
}

function closeProductModal() {
    document.getElementById('product-modal').classList.add('hidden');
    clearProductForm();
}

function previewImage(url) {
    const img = document.getElementById('img-preview');
    if (!img) return;
    if (url) {
        img.src = url; img.style.display = 'block';
    } else {
        img.style.display = 'none';
    }
}

async function saveProduct() {
    const token = localStorage.getItem('token');
    const editId = document.getElementById('edit-product-id').value;

    const sizesVal = document.getElementById('p-sizes').value.trim();
    const colorsVal = document.getElementById('p-colors').value.trim();
    const variants = {};
    if (sizesVal) variants.sizes = sizesVal.split(',').map(s => s.trim()).filter(Boolean);
    if (colorsVal) variants.colors = colorsVal.split(',').map(c => c.trim()).filter(Boolean);

    const body = {
        name: document.getElementById('p-name').value.trim(),
        category: document.getElementById('p-category').value,
        description: document.getElementById('p-desc').value.trim() || null,
        price: parseFloat(document.getElementById('p-price').value),
        mrp: parseFloat(document.getElementById('p-mrp').value),
        stock: parseInt(document.getElementById('p-stock').value) || 0,
        image_url: document.getElementById('p-image').value.trim() || null,
        tags: document.getElementById('p-tags').value.trim() || null,
        is_active: document.getElementById('p-active').value === 'true',
        variants: Object.keys(variants).length > 0 ? variants : null
    };

    if (!body.name || !body.price || !body.mrp) {
        showToast('error', 'Name, Price and MRP are required'); return;
    }
    if (body.price > body.mrp) {
        showToast('error', 'Selling price cannot exceed MRP'); return;
    }

    try {
        const url = editId ? `/api/products/${editId}` : '/api/products';
        const method = editId ? 'PUT' : 'POST';
        const res = await fetch(url, {
            method, headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
            body: JSON.stringify(body)
        });
        if (!res.ok) { const e = await res.json(); throw new Error(e.detail || 'Save failed'); }
        showToast('success', editId ? 'Product updated!' : 'Product created!');
        closeProductModal();
        loadAdminProducts();
    } catch (e) { showToast('error', e.message); }
}

function openDeleteModal(id, name) {
    deleteProductId = id;
    document.getElementById('delete-product-name').textContent = name;
    document.getElementById('delete-modal').classList.remove('hidden');
}

async function confirmDelete() {
    if (!deleteProductId) return;
    const token = localStorage.getItem('token');
    try {
        const res = await fetch(`/api/products/${deleteProductId}`, {
            method: 'DELETE', headers: { 'Authorization': 'Bearer ' + token }
        });
        if (!res.ok && res.status !== 204) throw new Error('Delete failed');
        showToast('success', 'Product deleted');
        document.getElementById('delete-modal').classList.add('hidden');
        deleteProductId = null;
        loadAdminProducts();
    } catch (e) { showToast('error', e.message); }
}

async function toggleProductActive(id, isActive) {
    const token = localStorage.getItem('token');
    try {
        await fetch(`/api/products/${id}`, {
            method: 'PUT', headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
            body: JSON.stringify({ is_active: isActive })
        });
        showToast('info', `Product ${isActive ? 'activated' : 'deactivated'}`);
        loadAdminProducts();
    } catch (e) { showToast('error', 'Update failed'); }
}

// ─── Orders ─────────────────────────────────────────────────────
let allAdminOrders = [];

async function loadAdminOrders() {
    const token = localStorage.getItem('token');
    const statusFilter = document.getElementById('status-filter')?.value || '';
    try {
        const res = await fetch('/api/orders', { headers: { 'Authorization': 'Bearer ' + token } });
        allAdminOrders = await res.json();
        const filtered = statusFilter ? allAdminOrders.filter(o => o.status === statusFilter) : allAdminOrders;
        renderOrderTable(filtered);
    } catch (e) { showToast('error', 'Failed to load orders'); }
}

function renderOrderTable(orders) {
    const tbody = document.getElementById('orders-tbody');
    if (!tbody) return;
    if (!orders.length) {
        tbody.innerHTML = '<tr><td colspan="8" style="text-align:center;padding:40px;color:rgba(255,255,255,0.3);">No orders found</td></tr>';
        return;
    }
    tbody.innerHTML = orders.map(o => {
        const date = new Date(o.created_at).toLocaleDateString('en-IN');
        return `<tr>
      <td><strong>#${o.id}</strong></td>
      <td style="color:rgba(255,255,255,0.6)">User #${o.user_id}</td>
      <td>${o.items.length} item(s)</td>
      <td><strong>₹${o.total.toLocaleString('en-IN')}</strong></td>
      <td><span class="status-badge ${o.is_paid ? 'status-delivered' : 'status-pending'}">${o.is_paid ? 'Paid' : 'Unpaid'}</span></td>
      <td><span class="status-badge status-${o.status}">${o.status}</span></td>
      <td style="color:rgba(255,255,255,0.4)">${date}</td>
      <td>
        <select class="sort-select" style="font-size:12px;padding:6px 8px;" onchange="updateOrderStatus(${o.id},this.value)">
          ${['pending', 'processing', 'shipped', 'delivered', 'cancelled'].map(s =>
            `<option value="${s}" ${o.status === s ? 'selected' : ''}>${s}</option>`
        ).join('')}
        </select>
      </td>
    </tr>`;
    }).join('');
}

async function updateOrderStatus(orderId, newStatus) {
    const token = localStorage.getItem('token');
    try {
        const res = await fetch(`/api/orders/${orderId}/status`, {
            method: 'PATCH', headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
            body: JSON.stringify({ status: newStatus })
        });
        if (!res.ok) throw new Error('Update failed');
        showToast('success', `Order #${orderId} → ${newStatus}`);
        loadAdminOrders();
    } catch (e) { showToast('error', e.message); }
}
