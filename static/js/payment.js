/* ─────────────────────────────────────────────────────────────────
   payment.js — Cart display, checkout flow, payment processing
   ───────────────────────────────────────────────────────────────── */

let selectedPaymentMethod = '';
let createdOrderId = null;

// ─── Cart Page Init ──────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    renderNavAuth();
    updateCartBadge();
    const cart = getCart();
    if (!cart.length) {
        document.getElementById('empty-cart').classList.remove('hidden');
    } else {
        document.getElementById('cart-content').classList.remove('hidden');
        renderCartItems();
        updateSummary();
    }
});

function renderCartItems() {
    const list = document.getElementById('cart-items-list');
    if (!list) return;
    const cart = getCart();
    document.getElementById('item-count').textContent = `${cart.length} item(s)`;
    list.innerHTML = cart.map(item => `
    <div class="cart-item" id="ci-${item.id}">
      <img class="ci-img" src="${item.image || 'https://via.placeholder.com/80'}" alt="${item.name}">
      <div class="ci-info">
        <div class="ci-name">${item.name}</div>
        <div class="ci-price">₹${(item.price * item.qty).toLocaleString('en-IN')}</div>
        <div class="ci-qty-row">
          <button class="ci-qty-btn" onclick="changeItemQty(${item.id}, -1)">−</button>
          <span class="ci-qty-num">${item.qty}</span>
          <button class="ci-qty-btn" onclick="changeItemQty(${item.id}, +1)">+</button>
          <span style="font-size:13px;color:var(--text-muted);">× ₹${item.price.toLocaleString('en-IN')}</span>
        </div>
      </div>
      <button class="ci-remove" onclick="removeCartItem(${item.id})" title="Remove">🗑</button>
    </div>`).join('');
}

function changeItemQty(id, delta) {
    const cart = getCart();
    const item = cart.find(i => i.id === id);
    if (!item) return;
    item.qty = Math.max(1, item.qty + delta);
    saveCart(cart);
    renderCartItems();
    updateSummary();
    updateCartBadge();
}

function removeCartItem(id) {
    let cart = getCart().filter(i => i.id !== id);
    saveCart(cart);
    if (!cart.length) { location.reload(); return; }
    renderCartItems();
    updateSummary();
    updateCartBadge();
}

function updateSummary() {
    const cart = getCart();
    const subtotal = cart.reduce((s, i) => s + i.price * i.qty, 0);
    const gst = subtotal * 0.18;
    const total = subtotal + gst;
    document.getElementById('sum-subtotal').textContent = '₹' + subtotal.toLocaleString('en-IN', { maximumFractionDigits: 2 });
    document.getElementById('sum-gst').textContent = '₹' + gst.toLocaleString('en-IN', { maximumFractionDigits: 2 });
    document.getElementById('sum-total').textContent = '₹' + total.toLocaleString('en-IN', { maximumFractionDigits: 2 });
}

// ─── Checkout Steps ──────────────────────────────────────────────
function toggleStep(n) {
    const step = document.getElementById(`step-${n}`);
    if (step) step.classList.toggle('active');
}

function goToPaymentStep() {
    const fields = ['addr-name', 'addr-phone', 'addr-line1', 'addr-city', 'addr-state', 'addr-pincode'];
    for (const id of fields) {
        const el = document.getElementById(id);
        if (!el || !el.value.trim()) { showToast('error', 'Please fill all address fields'); el?.focus(); return; }
    }
    if (!/^\d{6}$/.test(document.getElementById('addr-pincode').value)) {
        showToast('error', 'Pincode must be 6 digits'); return;
    }
    document.getElementById('step-1').classList.remove('active');
    document.getElementById('step-2').classList.add('active');
    document.getElementById('step-2').scrollIntoView({ behavior: 'smooth' });
}

function selectPayment(method, el) {
    selectedPaymentMethod = method;
    // Highlight selected
    document.querySelectorAll('.pay-opt').forEach(o => o.classList.remove('selected'));
    el.classList.add('selected');
    // Show sub-inputs
    document.getElementById('upi-area').classList.remove('show');
    document.getElementById('card-area').classList.remove('show');
    if (method === 'upi') document.getElementById('upi-area').classList.add('show');
    if (method === 'card') document.getElementById('card-area').classList.add('show');
}

function formatCard(input) {
    let val = input.value.replace(/\D/g, '').substring(0, 16);
    input.value = val.match(/.{1,4}/g)?.join(' ') || val;
}

// ─── Place Order ─────────────────────────────────────────────────
async function placeOrder() {
    const token = getToken();
    if (!token) { showToast('error', 'Please login to place an order'); setTimeout(() => location.href = '/login', 1200); return; }
    if (!selectedPaymentMethod) { showToast('error', 'Please select a payment method'); return; }

    const cart = getCart();
    if (!cart.length) { showToast('error', 'Your cart is empty'); return; }

    const address = {
        name: document.getElementById('addr-name').value.trim(),
        phone: document.getElementById('addr-phone').value.trim(),
        line1: document.getElementById('addr-line1').value.trim(),
        city: document.getElementById('addr-city').value.trim(),
        state: document.getElementById('addr-state').value.trim(),
        pincode: document.getElementById('addr-pincode').value.trim(),
    };

    // Show processing overlay
    document.getElementById('processing-overlay').classList.add('show');

    try {
        // Step 1: Create order in DB
        const orderRes = await fetch('/api/orders', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
            body: JSON.stringify({
                items: cart.map(i => ({ product_id: i.id, quantity: i.qty })),
                address,
                payment_method: selectedPaymentMethod
            })
        });
        if (!orderRes.ok) {
            const err = await orderRes.json();
            throw new Error(err.detail || 'Failed to create order');
        }
        const order = await orderRes.json();
        createdOrderId = order.id;

        if (selectedPaymentMethod === 'cod') {
            // COD: already marked as processing in backend (is_paid=true for cod)
            await simulateDelay(1500);
            showOrderSuccess(order.id);
            return;
        }

        // Step 2: Create Razorpay order
        const payRes = await fetch('/api/payments/create-order', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
            body: JSON.stringify({ order_id: order.id })
        });
        const payData = await payRes.json();

        if (payData.test_mode) {
            // Demo mode: simulate payment success after delay
            await simulateDelay(2500);
            await verifyPayment(order.id, payData.razorpay_order_id, 'pay_DEMO_' + Date.now(), 'demo_sig');
            return;
        }

        // Production: open Razorpay checkout
        document.getElementById('processing-overlay').classList.remove('show');
        openRazorpay(payData, token, order.id);

    } catch (err) {
        document.getElementById('processing-overlay').classList.remove('show');
        showToast('error', err.message);
    }
}

function simulateDelay(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

async function verifyPayment(orderId, razorpayOrderId, paymentId, signature) {
    const token = getToken();
    const res = await fetch('/api/payments/verify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
        body: JSON.stringify({
            order_id: orderId,
            razorpay_order_id: razorpayOrderId,
            razorpay_payment_id: paymentId,
            razorpay_signature: signature
        })
    });
    if (!res.ok) throw new Error('Payment verification failed');
    showOrderSuccess(orderId);
}

function openRazorpay(payData, token, orderId) {
    const options = {
        key: payData.key,
        amount: payData.amount,
        currency: 'INR',
        name: 'InstaShop',
        description: `Order #${orderId}`,
        order_id: payData.razorpay_order_id,
        handler: async function (response) {
            document.getElementById('processing-overlay').classList.add('show');
            try {
                await verifyPayment(orderId, response.razorpay_order_id, response.razorpay_payment_id, response.razorpay_signature);
            } catch (e) {
                document.getElementById('processing-overlay').classList.remove('show');
                showToast('error', 'Payment verification failed. Contact support.');
            }
        },
        prefill: {
            name: document.getElementById('addr-name').value,
            contact: document.getElementById('addr-phone').value
        },
        theme: { color: '#FF385C' },
        modal: { ondismiss: () => { document.getElementById('processing-overlay').classList.remove('show'); showToast('info', 'Payment cancelled'); } }
    };
    const rzp = new window.Razorpay(options);
    rzp.open();
}

function showOrderSuccess(orderId) {
    document.getElementById('processing-overlay').classList.remove('show');
    document.getElementById('cart-content').classList.add('hidden');
    document.getElementById('empty-cart').classList.add('hidden');
    document.getElementById('success-screen').classList.add('show');
    document.getElementById('order-id-display').textContent = `Order ID: #${orderId}`;
    // Clear cart
    saveCart([]);
    updateCartBadge();
}
