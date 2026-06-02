// static/js/map.js

// マップの初期化
const map = L.map('map').setView([33.5904, 130.4017], 13);

L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap contributors'
}).addTo(map);

// データ管理用
let selectedSpots = [];
let allMarkerObjects = []; 
let activeCategories = new Set(['history', 'museum', 'gourmet', 'nature', 'shopping', 'viewpoint', 'shrine', 'chain']);

const categoryNames = {
    'history': '歴史・名所',
    'museum': '博物館・美術館',
    'gourmet': '地元グルメ',
    'nature': '自然・公園',
    'shopping': 'ショッピング',
    'viewpoint': '展望・夜景',
    'shrine': '神社仏閣',
    'chain': '全国チェーン'
};

function createCustomIcon(category) {
    return L.divIcon({
        className: 'custom-div-icon',
        html: `<div class="custom-marker marker-${category}"></div>`,
        iconSize: [30, 42],
        iconAnchor: [15, 42],
        popupAnchor: [0, -42]
    });
}

function updateMarkers() {
    const searchInput = document.getElementById('spot-search-input');
    const searchText = searchInput ? searchInput.value.toLowerCase().trim() : "";

    let visibleCount = 0; // 表示中のスポット数をカウント

    allMarkerObjects.forEach(obj => {
        const matchesCategory = activeCategories.has(obj.category);
        const matchesSearch = obj.name.toLowerCase().includes(searchText);

        if (matchesCategory && matchesSearch) {
            if (!map.hasLayer(obj.marker)) {
                map.addLayer(obj.marker);
            }
            visibleCount++; // 表示されるマーカーをカウント
        } else {
            if (map.hasLayer(obj.marker)) {
                map.removeLayer(obj.marker);
            }
        }
    });

    // カテゴリフィルターの総件数を更新
    const categoryCountBadge = document.getElementById('category-count');
    if (categoryCountBadge) {
        categoryCountBadge.textContent = `${visibleCount}件表示中`;
    }
}

// データ取得
fetch(window.SCRIPT_ROOT + '/api/spots')
    .then(response => response.json())
    .then(spots => {
        spots.forEach(spot => {
            const marker = L.marker([spot.lat, spot.lng], {
                icon: createCustomIcon(spot.category)
            });

            const popupContent = `
                <div class="popup-content">
                    <h6>${spot.name}</h6>
                    <span class="badge bg-secondary mb-2">${categoryNames[spot.category] || spot.category}</span>
                    <p class="small">${spot.description || ''}</p>
                    <button class="btn btn-sm btn-primary select-spot-btn" 
                            onclick="toggleSpot(${spot.id}, '${spot.name.replace(/'/g, "\\'")}', '${spot.category}')"
                            id="btn-${spot.id}">
                        選択する
                    </button>
                </div>
            `;
            marker.bindPopup(popupContent);
            
            allMarkerObjects.push({
                marker: marker,
                category: spot.category,
                name: spot.name,
                id: spot.id,
                data: spot
            });

            marker.addTo(map);
        });

        // 初回ロード時に総件数を更新
        updateMarkers();

        checkSessionSuggestions();
    })
    .catch(error => console.error('スポット読み込みエラー:', error));

document.querySelectorAll('.category-filter').forEach(checkbox => {
    checkbox.addEventListener('change', function() {
        if (this.checked) activeCategories.add(this.value);
        else activeCategories.delete(this.value);
        updateMarkers();
    });
});

document.getElementById('spot-search-input')?.addEventListener('input', updateMarkers);

window.toggleSpot = function(id, name, category) {
    const index = selectedSpots.findIndex(s => s.id === id);
    const markerObj = allMarkerObjects.find(obj => obj.id === id);
    
    if (index === -1) {
        if (selectedSpots.length >= 7) {
            alert('選択できるスポットは最大7つまでです');
            return;
        }
        selectedSpots.push({ id, name, category });
        if (markerObj && markerObj.marker.getElement()) {
            markerObj.marker.getElement().classList.add('selected-marker-icon');
        }
    } else {
        selectedSpots.splice(index, 1);
        if (markerObj && markerObj.marker.getElement()) {
            markerObj.marker.getElement().classList.remove('selected-marker-icon');
        }
    }
    
    // UI全体を更新（リスト表示もここで行う）
    updateUI();
};

// ★ここが重要な更新ポイント
function updateUI() {
    const btn = document.getElementById('generate-plan-btn');
    const countSpan = document.getElementById('selected-count');
    const listContainer = document.getElementById('selected-spots-list');
    
    // 1. ボタンと件数の更新
    if (selectedSpots.length > 0) {
        btn.disabled = false;
        btn.textContent = `プラン生成 (${selectedSpots.length}箇所)`;
    } else {
        btn.disabled = true;
        btn.textContent = 'この内容でプラン生成';
    }
    countSpan.textContent = `現在: ${selectedSpots.length}箇所`;

    // 2. ポップアップ内のボタン表示を同期
    allMarkerObjects.forEach(obj => {
        const btnInPopup = document.getElementById(`btn-${obj.id}`);
        const isSelected = selectedSpots.some(s => s.id === obj.id);
        
        if (btnInPopup) {
            if (isSelected) {
                btnInPopup.textContent = '解除する';
                btnInPopup.classList.replace('btn-primary', 'btn-danger');
            } else {
                btnInPopup.textContent = '選択する';
                btnInPopup.classList.replace('btn-danger', 'btn-primary');
            }
        }
    });

    // 3. サイドバーのリスト表示を更新
    if (listContainer) {
        listContainer.innerHTML = ''; // 一旦空にする

        if (selectedSpots.length === 0) {
            listContainer.innerHTML = `
                <li class="list-group-item text-muted small text-center p-3" id="empty-message">
                    マップからスポットを選択してください
                </li>
            `;
        } else {
            selectedSpots.forEach(spot => {
                const li = document.createElement('li');
                li.className = 'list-group-item d-flex justify-content-between align-items-center p-2';
                li.innerHTML = `
                    <span class="small fw-bold text-truncate" style="max-width: 160px;">${spot.name}</span>
                    <button class="btn btn-sm btn-outline-danger" style="padding: 0px 6px;" 
                            onclick="toggleSpot(${spot.id}, '${spot.name}', '${spot.category}')">
                        ×
                    </button>
                `;
                listContainer.appendChild(li);
            });
        }
    }
}

function checkSessionSuggestions() {
    const suggestedSpotsJson = sessionStorage.getItem('chatSuggestedSpots');
    if (suggestedSpotsJson) {
        const suggestedSpots = JSON.parse(suggestedSpotsJson);
        suggestedSpots.forEach(s => toggleSpot(s.id, s.name, s.category));
        
        const savedDuration = sessionStorage.getItem('chatDuration');
        if (savedDuration) document.getElementById('duration').value = savedDuration;
        
        sessionStorage.removeItem('chatSuggestedSpots');
        sessionStorage.removeItem('chatDuration');
        sessionStorage.removeItem('chatDeparture');
    }
}

// プラン生成ボタン
document.getElementById('generate-plan-btn')?.addEventListener('click', async function() {
    const btn = this;
    btn.disabled = true;
    btn.textContent = '生成中...';
    
    const departure = document.getElementById('departure').value;
    const duration = document.getElementById('duration').value;
    
    try {
        const generateResponse = await fetch(window.SCRIPT_ROOT + '/api/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                spots: selectedSpots,
                departure: departure,
                duration: duration
            })
        });
        
        const result = await generateResponse.json();
        
        const saveResponse = await fetch(window.SCRIPT_ROOT + '/api/plans', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                title: result.title || `福岡観光プラン (${selectedSpots.length}箇所)`,
                departure: departure,
                duration: duration,
                generated_text: JSON.stringify(result),
                spot_ids: selectedSpots.map(s => s.id)
            })
        });
        
        const saveResult = await saveResponse.json();
        window.location.href = `${window.SCRIPT_ROOT}/pamphlet/${saveResult.plan_id}`;
        
    } catch (error) {
        console.error(error);
        alert('プラン生成に失敗しました');
        btn.disabled = false;
        btn.textContent = 'この内容でプラン生成';
    }
});