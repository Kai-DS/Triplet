// static/js/chat.js

let conversationHistory = [];
let allSpots = []; 

// 1. ページ読み込み時にスポットデータを全件取得
document.addEventListener('DOMContentLoaded', async function() {
    try {
        const response = await fetch(window.SCRIPT_ROOT + '/api/spots');
        allSpots = await response.json();
        console.log(`${allSpots.length}件のスポットデータを読み込みました`);
    } catch (error) {
        console.error('スポットデータの読み込みエラー:', error);
    }
    
    // イベントリスナー設定
    const input = document.getElementById('user-input');
    if (input) {
        input.addEventListener('keypress', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });
    }

    const sendBtn = document.getElementById('send-btn');
    if (sendBtn) {
        sendBtn.addEventListener('click', sendMessage);
    }
    
    const resetBtn = document.getElementById('reset-btn');
    if (resetBtn) {
        resetBtn.addEventListener('click', function() {
            if (confirm('会話履歴をリセットしますか？')) {
                location.reload();
            }
        });
    }
});

// クイックアクション
function sendQuickMessage(message) {
    const input = document.getElementById('user-input');
    if (input) {
        input.value = message;
        sendMessage();
    }
}

// 2. メッセージ送信
async function sendMessage() {
    const input = document.getElementById('user-input');
    const message = input.value.trim();
    if (!message) return;

    appendMessage('user', message);
    input.value = '';

    const loadingId = showLoading();

    try {
        const response = await fetch(window.SCRIPT_ROOT + '/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: message,
                history: conversationHistory
            })
        });

        const data = await response.json();
        removeLoading(loadingId);

        if (data.error) {
            appendMessage('assistant', 'すみません、エラーが発生しました。');
        } else {
            appendMessage('assistant', data.response);
            
            conversationHistory.push({ role: "user", content: message });
            conversationHistory.push({ role: "model", content: data.response });
            
            // スポット検出とボタン表示を実行
            detectSpotsAndShowButtons(data.response, message);
        }

    } catch (error) {
        removeLoading(loadingId);
        console.error('Error:', error);
        appendMessage('assistant', '通信エラーが発生しました。');
    }
}

// メッセージ表示
function appendMessage(role, text) {
    const chatMessages = document.getElementById('chat-messages');
    const div = document.createElement('div');
    div.className = `message ${role}-message`;

    // 改行を<br>タグに変換して見やすくする
    div.innerHTML = text.replace(/\n/g, '<br>');

    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// ローディング表示
function showLoading() {
    const chatMessages = document.getElementById('chat-messages');
    const div = document.createElement('div');
    div.className = 'message assistant-message loading-message';
    div.innerHTML = '<span class="loading-dots">考え中<span>.</span><span>.</span><span>.</span></span>';
    const loadingId = 'loading-' + Date.now();
    div.id = loadingId;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return loadingId;
}

// ローディング削除
function removeLoading(loadingId) {
    const loadingDiv = document.getElementById(loadingId);
    if (loadingDiv) {
        loadingDiv.remove();
    }
}

// ユーザーメッセージから時間帯を判定
// 重要: 「1日」が含まれていたら、他のキーワード（朝、夜など）があっても必ず「1日」と判定する
function detectDurationFromMessage(message) {
    const messageLower = message.toLowerCase();

    // ★最優先: 1日プランの判定
    // 「1日」「一日」などが含まれていたら、他のキーワードに関係なく1日プランとする
    const oneDayKeywords = [
        '1日', '１日', '一日', 'いちにち', '丸一日', 'まる一日', '終日',
        '朝から夜', '朝から晩', '朝から夕方', '朝夕', '1日観光', '一日観光', '１日観光',
        '1日プラン', '１日プラン', '一日プラン',
        '9時から18時', '9時から17時', '丸々', 'フル', '通して'
    ];
    if (oneDayKeywords.some(keyword => messageLower.includes(keyword))) {
        return "1日";
    }

    // 夕方から半日の判定
    const eveningKeywords = [
        '夕方', '夜', 'ディナー', '晩', 'イブニング', '夕飯', '夜ご飯', '夜景',
        '17時', '18時', '19時', '20時', '21時', '夕から', '夜から', '夕方から'
    ];
    if (eveningKeywords.some(keyword => messageLower.includes(keyword))) {
        return "夕方から半日";
    }

    // 朝から半日の判定
    const morningKeywords = [
        '朝', '午前', 'モーニング', 'ランチ', '昼', '半日',
        '9時', '10時', '11時', '12時', '朝から'
    ];
    if (morningKeywords.some(keyword => messageLower.includes(keyword))) {
        return "朝から半日";
    }

    // 判定できない場合はデフォルト
    return "朝から半日";
}

// スポット検出とボタン表示
function detectSpotsAndShowButtons(aiResponse, userMessage) {
    if (!allSpots || allSpots.length === 0) {
        console.log('スポットデータがまだロードされていません');
        return;
    }

    const detectedSpots = [];
    const detectedSpotNames = new Set();

    // AIの応答から時刻パターン（HH:MM）を使ってスポット名を抽出
    const lines = aiResponse.split('\n');
    const timePattern = /(\d{1,2}:\d{2})\s+(.+)/;

    for (const line of lines) {
        const match = line.match(timePattern);
        if (match) {
            const spotText = match[2].trim();
            // 「出発」「到着」「移動」などは除外
            if (spotText.includes('出発') || spotText.includes('到着') || spotText.includes('移動')) {
                continue;
            }

            // データベースからスポット名を検索（完全一致優先）
            for (const spot of allSpots) {
                if (spotText === spot.name || spotText.includes(spot.name)) {
                    if (!detectedSpotNames.has(spot.name)) {
                        detectedSpotNames.add(spot.name);
                        detectedSpots.push({
                            id: spot.id,
                            name: spot.name,
                            category: spot.category
                        });
                        break; // 最初に見つかったスポットのみを追加
                    }
                }
            }
        }
    }

    if (detectedSpots.length > 0) {
        // ユーザーメッセージから時間帯を判定
        const duration = detectDurationFromMessage(userMessage);
        showMapNavigationButton(detectedSpots, duration);
    }
}

// マップ遷移ボタン表示
function showMapNavigationButton(spots, duration) {
    const chatMessages = document.getElementById('chat-messages');
    const existingBtn = document.getElementById('map-nav-button-container');
    if (existingBtn) {
        existingBtn.remove();
    }

    // 時間帯の表示名
    let durationLabel = "";
    if (duration === "1日") {
        durationLabel = "（1日プラン）";
    } else if (duration === "夕方から半日") {
        durationLabel = "（夕方から半日）";
    } else {
        durationLabel = "（朝から半日）";
    }

    const btnContainer = document.createElement('div');
    btnContainer.id = 'map-nav-button-container';
    btnContainer.className = 'text-center my-3';
    btnContainer.innerHTML = `
        <button class="btn btn-success btn-lg" onclick="navigateToMap()">
            <i class="bi bi-map"></i> このスポットでプランを作る<br>
            <small>${spots.length}件 ${durationLabel}</small>
        </button>
    `;

    chatMessages.appendChild(btnContainer);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    // セッションストレージに保存（時間帯も含める）
    sessionStorage.setItem('chatSuggestedSpots', JSON.stringify(spots));
    sessionStorage.setItem('chatDuration', duration);
}

// マップページへ遷移
function navigateToMap() {
    window.location.href = window.SCRIPT_ROOT + '/map';
}