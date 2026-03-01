// API ベースURL（相対パスでポート非依存）
const API_BASE = '';

// ユーティリティ
const formatDate = (dateStr) => {
    if (!dateStr) return '-';
    const d = new Date(dateStr);
    return d.toLocaleDateString('ja-JP');
};

const formatCurrency = (n) => {
    if (n == null) return '-';
    return new Intl.NumberFormat('ja-JP').format(n) + '円';
};

const calcYield = (b) => {
    const val = b.benefit_value;
    const cost = b.holding?.acquisition_cost;
    if (!val || !cost || cost <= 0) return null;
    return (val / cost * 100).toFixed(2);
};

// タブ切り替え
document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        btn.classList.add('active');
        document.getElementById(`${btn.dataset.tab}-tab`).classList.add('active');
        if (btn.dataset.tab === 'holdings') loadHoldings();
        if (btn.dataset.tab === 'benefits') { loadHoldings().then(() => loadBenefits()); }
        if (btn.dataset.tab === 'calendar') loadCalendar();
    });
});

// ========== 保有銘柄 ==========
async function loadHoldings() {
    const res = await fetch(`${API_BASE}/api/holdings`);
    const holdings = await res.json();
    const list = document.getElementById('holdingsList');
    list.innerHTML = holdings.length === 0
        ? '<p class="empty-message">保有銘柄がありません。上記フォームから登録してください。</p>'
        : holdings.map(h => `
            <div class="list-item" data-id="${h.id}">
                <div class="item-main">
                    <strong>${h.stock_name}</strong> (${h.stock_code})
                    <span class="item-meta">${h.quantity}株 / ${formatCurrency(h.acquisition_cost)}</span>
                </div>
                <div class="item-actions">
                    <button class="btn btn-small btn-edit" data-id="${h.id}">編集</button>
                    <button class="btn btn-small btn-view-benefits" data-id="${h.id}">優待</button>
                    <button class="btn btn-small btn-danger btn-delete" data-id="${h.id}">削除</button>
                </div>
            </div>
        `).join('');
    list.querySelectorAll('.btn-edit').forEach(b => b.addEventListener('click', () => openHoldingModal(b.dataset.id)));
    list.querySelectorAll('.btn-delete').forEach(b => b.addEventListener('click', () => deleteHolding(b.dataset.id)));
    list.querySelectorAll('.btn-view-benefits').forEach(b => b.addEventListener('click', () => {
        document.querySelector('[data-tab="benefits"]').click();
        document.getElementById('filterHolding').value = b.dataset.id;
        document.getElementById('applyFilter').click();
    }));
    updateHoldingSelects(holdings);
}

function updateHoldingSelects(holdings) {
    holdingsCache = holdings;
    const opts = holdings.map(h => `<option value="${h.id}">${h.stock_name} (${h.stock_code})</option>`).join('');
    document.getElementById('benefitHoldingId').innerHTML = '<option value="">銘柄を選択</option>' + opts;
    document.getElementById('filterHolding').innerHTML = '<option value="">全銘柄</option>' + opts;
}

async function createHolding(e) {
    e.preventDefault();
    let stock_code = document.getElementById('stockCode').value.trim();
    let stock_name = document.getElementById('stockName').value.trim();
    const quantity = parseInt(document.getElementById('quantity').value) || 0;
    const acquisition_cost = parseFloat(document.getElementById('acquisitionCost').value) || 0;

    if (!stock_code) {
        alert('証券コードを入力してください');
        return;
    }
    // 銘柄名が空の場合はマスタから取得を試みる（blur を待たずに登録した場合の対応）
    if (!stock_name) {
        try {
            const masterRes = await fetch(`${API_BASE}/api/master/stock/${stock_code}`);
            if (masterRes.ok) {
                const masterData = await masterRes.json();
                stock_name = masterData.stock_name || '';
                document.getElementById('stockName').value = stock_name;
            }
        } catch (err) {
            console.warn('マスタ取得エラー:', err);
        }
        if (!stock_name) {
            alert('マスタにない銘柄です。銘柄名を入力するか、別の証券コードを試してください。');
            return;
        }
    }

    const data = { stock_code, stock_name, quantity, acquisition_cost };
    const res = await fetch(`${API_BASE}/api/holdings`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
    });
    const result = await res.json();
    if (!res.ok) {
        alert(result.error || '登録に失敗しました');
        return;
    }
    document.getElementById('holdingForm').reset();
    document.getElementById('stockName').removeAttribute('readonly');
    loadHoldings();
}

async function openHoldingModal(id) {
    const res = await fetch(`${API_BASE}/api/holdings/${id}`);
    const h = await res.json();
    document.getElementById('editHoldingId').value = h.id;
    document.getElementById('editStockCode').value = h.stock_code;
    document.getElementById('editStockName').value = h.stock_name;
    document.getElementById('editQuantity').value = h.quantity;
    document.getElementById('editAcquisitionCost').value = h.acquisition_cost;
    document.getElementById('holdingModal').classList.add('active');
}

async function updateHolding(e) {
    e.preventDefault();
    const id = document.getElementById('editHoldingId').value;
    await fetch(`${API_BASE}/api/holdings/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            stock_code: document.getElementById('editStockCode').value.trim(),
            stock_name: document.getElementById('editStockName').value.trim(),
            quantity: parseInt(document.getElementById('editQuantity').value) || 0,
            acquisition_cost: parseFloat(document.getElementById('editAcquisitionCost').value) || 0,
        }),
    });
    document.getElementById('holdingModal').classList.remove('active');
    loadHoldings();
}

async function deleteHolding(id) {
    if (!confirm('この銘柄を削除しますか？紐づく優待も削除されます。')) return;
    await fetch(`${API_BASE}/api/holdings/${id}`, { method: 'DELETE' });
    loadHoldings();
}

// ========== 優待 ==========
let benefitTypes = [];
let allBenefits = [];

async function loadBenefitTypes() {
    const res = await fetch(`${API_BASE}/api/benefit-types`);
    benefitTypes = await res.json();
    const opts = benefitTypes.map(t => `<option value="${t.id}">${t.name}</option>`).join('');
    document.getElementById('benefitTypeId').innerHTML = '<option value="">種類を選択</option>' + opts;
    document.getElementById('filterType').innerHTML = '<option value="">全種類</option>' + opts;
}

async function loadBenefits() {
    const holdingId = document.getElementById('filterHolding').value;
    const typeId = document.getElementById('filterType').value;
    let url = `${API_BASE}/api/benefits`;
    const params = [];
    if (holdingId) params.push(`holding_id=${holdingId}`);
    if (typeId) params.push(`benefit_type_id=${typeId}`);
    if (params.length) url += '?' + params.join('&');
    const res = await fetch(url);
    allBenefits = await res.json();
    const list = document.getElementById('benefitsList');
    list.innerHTML = allBenefits.length === 0
        ? '<p class="empty-message">優待がありません。</p>'
        : allBenefits.map(b => {
            const delivery = b.delivery || {};
            const statusLabel = { pending: '未着', expected: '着予定', received: '着済' }[delivery.status] || '未着';
            const typeName = b.benefit_type ? b.benefit_type.name : '-';
            return `
            <div class="list-item benefit-item" data-id="${b.id}">
                <div class="item-main">
                    <strong>${b.holding ? b.holding.stock_name : '-'}</strong>
                    <span class="badge badge-${delivery.status || 'pending'}">${statusLabel}</span>
                    <span class="badge badge-type">${typeName}</span>
                    <p class="item-desc">${b.description}</p>
                    <span class="item-meta">
                        期限: ${formatDate(b.expiry_date)} | リマインド: ${formatDate(b.reminder_date)}
                        ${calcYield(b) ? ` | 利回り: ${calcYield(b)}%` : ''}
                    </span>
                </div>
                <div class="item-actions">
                    <button class="btn btn-small btn-primary btn-view-benefit" data-id="${b.id}">詳細</button>
                    <button class="btn btn-small btn-danger btn-delete-benefit" data-id="${b.id}">削除</button>
                </div>
            </div>
        `}).join('');
    list.querySelectorAll('.btn-view-benefit').forEach(b => b.addEventListener('click', () => openBenefitModal(b.dataset.id)));
    list.querySelectorAll('.btn-delete-benefit').forEach(b => b.addEventListener('click', () => deleteBenefit(b.dataset.id)));
}

async function createBenefit(e) {
    e.preventDefault();
    const holdingId = document.getElementById('benefitHoldingId').value;
    if (!holdingId) {
        alert('銘柄を選択してください');
        return;
    }
    const data = {
        holding_id: parseInt(holdingId),
        benefit_type_id: document.getElementById('benefitTypeId').value || null,
        description: document.getElementById('benefitDescription').value.trim(),
        benefit_value: document.getElementById('benefitValue').value ? parseFloat(document.getElementById('benefitValue').value) : null,
        rights_month: document.getElementById('rightsMonth').value ? parseInt(document.getElementById('rightsMonth').value) : null,
        conditions: document.getElementById('benefitConditions').value.trim() || null,
        expiry_date: document.getElementById('expiryDate').value || null,
        reminder_date: document.getElementById('reminderDate').value || null,
    };
    if (!data.description) {
        alert('優待内容を入力してください');
        return;
    }
    await fetch(`${API_BASE}/api/benefits`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
    });
    document.getElementById('benefitForm').reset();
    loadBenefits();
}

async function openBenefitModal(id) {
    const res = await fetch(`${API_BASE}/api/benefits/${id}`);
    const b = await res.json();
    const delivery = b.delivery || {};
    const typeName = b.benefit_type ? b.benefit_type.name : '-';
    const holding = b.holding || {};
    const acquisitionCost = holding.acquisition_cost || 0;

    let usageHtml = '';
    const usageRes = await fetch(`${API_BASE}/api/benefits/${id}/usage`);
    const usages = await usageRes.json();
    if (usages.length > 0) {
        usageHtml = '<h4>利用記録</h4>' + usages.map(u => `
            <div class="usage-record">
                <span>${formatDate(u.used_date)}</span>
                <p>${u.memo || '-'}</p>
            </div>
        `).join('');
    }

    document.getElementById('benefitModalContent').innerHTML = `
        <div class="benefit-detail">
            <p><strong>銘柄:</strong> ${holding.stock_name} (${holding.stock_code})</p>
            <p><strong>種類:</strong> ${typeName}</p>
            <p><strong>内容:</strong> ${b.description}</p>
            <p><strong>条件:</strong> ${b.conditions || '-'}</p>
            <p><strong>権利確定月:</strong> ${b.rights_month ? b.rights_month + '月' : '-'}</p>
            <p><strong>優待価値:</strong> ${b.benefit_value ? formatCurrency(b.benefit_value) : '-'}</p>
            <p><strong>利用期限:</strong> ${formatDate(b.expiry_date)}</p>
            <p><strong>リマインド日:</strong> ${formatDate(b.reminder_date)}</p>
            ${calcYield(b) ? `<p><strong>利回り:</strong> ${calcYield(b)}%</p>` : ''}
            <hr>
            <h4>到着状況</h4>
            <div class="delivery-edit">
                <select id="editDeliveryStatus">
                    <option value="pending" ${delivery.status === 'pending' ? 'selected' : ''}>未着</option>
                    <option value="expected" ${delivery.status === 'expected' ? 'selected' : ''}>着予定</option>
                    <option value="received" ${delivery.status === 'received' ? 'selected' : ''}>着済</option>
                </select>
                <label>到着予定日 <input type="date" id="editExpectedDate" value="${delivery.expected_date || ''}"></label>
                <label>到着日 <input type="date" id="editReceivedDate" value="${delivery.received_date || ''}"></label>
                <button class="btn btn-small btn-primary" id="saveDelivery">保存</button>
            </div>
            <hr>
            <h4>優待価値・期限</h4>
            <div class="expiry-edit">
                <label>優待価値（円） <input type="number" id="editBenefitValue" value="${b.benefit_value || ''}" min="0" step="1"></label>
                <label>利用期限 <input type="date" id="editExpiryDate" value="${b.expiry_date || ''}"></label>
                <label>リマインド日 <input type="date" id="editReminderDate" value="${b.reminder_date || ''}"></label>
                <button class="btn btn-small btn-primary" id="saveExpiry">保存</button>
            </div>
            <hr>
            <h4>利用メモを追加</h4>
            <form id="usageForm">
                <input type="date" id="usageDate" class="input-field">
                <textarea id="usageMemo" placeholder="メモ" class="input-field" rows="2"></textarea>
                <button type="submit" class="btn btn-small btn-success">追加</button>
            </form>
            ${usageHtml}
            <hr>
            <h4>共有</h4>
            <div class="share-actions">
                <button class="btn btn-small btn-primary" id="copyShareBtn" data-id="${b.id}">共有テキストをコピー</button>
                <button class="btn btn-small btn-primary" id="shareNativeBtn" data-id="${b.id}">共有（Web Share API）</button>
            </div>
        </div>
    `;

    document.getElementById('benefitModal').classList.add('active');

    document.getElementById('copyShareBtn').addEventListener('click', async () => {
        const res = await fetch(`${API_BASE}/api/benefits/${id}/share`);
        const d = await res.json();
        const text = `【株主優待】${d.stock_name || ''}: ${d.description || ''} 期限: ${formatDate(d.expiry_date)}`;
        await navigator.clipboard.writeText(text);
        document.getElementById('copyShareBtn').textContent = 'コピーしました';
        setTimeout(() => { document.getElementById('copyShareBtn').textContent = '共有テキストをコピー'; }, 2000);
    });

    if (navigator.share) {
        document.getElementById('shareNativeBtn').addEventListener('click', async () => {
            const res = await fetch(`${API_BASE}/api/benefits/${id}/share`);
            const d = await res.json();
            const text = `【株主優待】${d.stock_name || ''}: ${d.description || ''} 期限: ${formatDate(d.expiry_date)}`;
            try {
                await navigator.share({ title: '株主優待', text: text, url: window.location.href });
            } catch (e) {}
        });
    } else {
        document.getElementById('shareNativeBtn').style.display = 'none';
    }

    document.getElementById('saveDelivery').addEventListener('click', async () => {
        await fetch(`${API_BASE}/api/benefits/${id}/delivery`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                status: document.getElementById('editDeliveryStatus').value,
                expected_date: document.getElementById('editExpectedDate').value || null,
                received_date: document.getElementById('editReceivedDate').value || null,
            }),
        });
        openBenefitModal(id);
    });

    document.getElementById('saveExpiry').addEventListener('click', async () => {
        await fetch(`${API_BASE}/api/benefits/${id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                benefit_value: document.getElementById('editBenefitValue').value ? parseFloat(document.getElementById('editBenefitValue').value) : null,
                expiry_date: document.getElementById('editExpiryDate').value || null,
                reminder_date: document.getElementById('editReminderDate').value || null,
            }),
        });
        openBenefitModal(id);
    });

    document.getElementById('copyShareBtn').addEventListener('click', async () => {
        const res = await fetch(`${API_BASE}/api/benefits/${id}/share`);
        const d = await res.json();
        const text = `【株主優待】${d.stock_name || ''}: ${d.description || ''} 期限: ${formatDate(d.expiry_date)}`;
        await navigator.clipboard.writeText(text);
        document.getElementById('copyShareBtn').textContent = 'コピーしました';
        setTimeout(() => { document.getElementById('copyShareBtn').textContent = '共有テキストをコピー'; }, 2000);
    });

    if (navigator.share) {
        document.getElementById('shareNativeBtn').addEventListener('click', async () => {
            const res = await fetch(`${API_BASE}/api/benefits/${id}/share`);
            const d = await res.json();
            const text = `【株主優待】${d.stock_name || ''}: ${d.description || ''} 期限: ${formatDate(d.expiry_date)}`;
            try {
                await navigator.share({
                    title: '株主優待',
                    text: text,
                    url: window.location.href
                });
            } catch (e) {}
        });
    } else {
        document.getElementById('shareNativeBtn').style.display = 'none';
    }

    document.getElementById('usageForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        await fetch(`${API_BASE}/api/benefits/${id}/usage`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                used_date: document.getElementById('usageDate').value || null,
                memo: document.getElementById('usageMemo').value.trim() || null,
            }),
        });
        openBenefitModal(id);
    });
}

async function deleteBenefit(id) {
    if (!confirm('この優待を削除しますか？')) return;
    await fetch(`${API_BASE}/api/benefits/${id}`, { method: 'DELETE' });
    loadBenefits();
    document.getElementById('benefitModal').classList.remove('active');
}

// フィルタ適用
document.getElementById('applyFilter').addEventListener('click', loadBenefits);

let holdingsCache = [];

// ========== カレンダー ==========
let calendarYear = new Date().getFullYear();

async function loadCalendar() {
    const res = await fetch(`${API_BASE}/api/calendar?year=${calendarYear}`);
    const events = await res.json();
    document.getElementById('calendarYear').textContent = `${calendarYear}年`;

    const months = Array.from({ length: 12 }, (_, i) => i + 1);
    const byMonth = {};
    months.forEach(m => byMonth[m] = []);

    events.forEach(e => {
        const month = parseInt(e.date.split('-')[1]);
        if (byMonth[month]) byMonth[month].push(e);
    });

    document.getElementById('calendarView').innerHTML = months.map(m => {
        const items = byMonth[m] || [];
        return `
            <div class="calendar-month">
                <h3>${m}月</h3>
                <div class="calendar-events">
                    ${items.length === 0 ? '<p class="empty-message">なし</p>' : items.map(i => `
                        <div class="calendar-event calendar-${i.type}">
                            <span class="event-date">${i.date}</span>
                            <span class="event-title">${i.title}</span>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    }).join('');
}

document.getElementById('calendarPrev').addEventListener('click', () => {
    calendarYear--;
    loadCalendar();
});
document.getElementById('calendarNext').addEventListener('click', () => {
    calendarYear++;
    loadCalendar();
});

// ========== モーダル閉じる ==========
document.querySelectorAll('.modal-close').forEach(btn => {
    btn.addEventListener('click', () => {
        btn.closest('.modal').classList.remove('active');
    });
});
window.addEventListener('click', (e) => {
    if (e.target.classList.contains('modal')) {
        e.target.classList.remove('active');
    }
});

// ========== PWA & リマインド ==========
if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => {});
}

async function checkReminders() {
    const res = await fetch(`${API_BASE}/api/reminders`);
    const reminders = await res.json();
    if (reminders.length === 0) return;
    if (Notification.permission === 'granted') {
        reminders.slice(0, 3).forEach((b) => {
            new Notification('株主優待リマインド', {
                body: `${b.holding?.stock_name || '銘柄'}: ${b.description?.slice(0, 50) || ''}... 期限: ${formatDate(b.expiry_date)}`,
                icon: '/icon/192'
            });
        });
    } else if (Notification.permission !== 'denied') {
        const perm = await Notification.requestPermission();
        if (perm === 'granted') checkReminders();
    }
}

// 証券コード入力でマスタから銘柄名を取得
document.getElementById('stockCode').addEventListener('blur', async () => {
    const code = document.getElementById('stockCode').value.trim();
    const stockNameEl = document.getElementById('stockName');
    if (!code) {
        stockNameEl.value = '';
        stockNameEl.removeAttribute('readonly');
        return;
    }
    try {
        const res = await fetch(`${API_BASE}/api/master/stock/${code}`);
        if (res.ok) {
            const data = await res.json();
            stockNameEl.value = data.stock_name || '';
            stockNameEl.setAttribute('readonly', 'readonly');
        } else {
            stockNameEl.value = '';
            stockNameEl.removeAttribute('readonly');
        }
    } catch (e) {
        stockNameEl.value = '';
        stockNameEl.removeAttribute('readonly');
    }
});

// ========== 初期化 ==========
document.getElementById('holdingForm').addEventListener('submit', createHolding);
document.getElementById('benefitForm').addEventListener('submit', createBenefit);
document.getElementById('holdingEditForm').addEventListener('submit', updateHolding);

document.addEventListener('DOMContentLoaded', async () => {
    await loadBenefitTypes();
    await loadHoldings();
    setTimeout(checkReminders, 1000);
});
