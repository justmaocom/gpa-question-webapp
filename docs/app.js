// Shared by every page. The current practice lives in sessionStorage,
// cross-practice stats in localStorage: {sessions, categories: {id: {name, total, correct}}}.

function loadStats() {
    return JSON.parse(localStorage.getItem('gpa_stats')) || {sessions: 0, categories: {}};
}

function saveStats(stats) {
    localStorage.setItem('gpa_stats', JSON.stringify(stats));
}

function percent(correct, total) {
    return total > 0 ? Math.round(correct / total * 1000) / 10 : 0;
}

fetch('https://api.github.com/repos/justmaocom/gpa-question-webapp')
    .then(r => r.json())
    .then(data => {
        if (data.stargazers_count !== undefined) {
            document.getElementById('github-stars').textContent = data.stargazers_count;
        }
    })
    .catch(() => {});

// Google Analytics，與部落格 justmao.com 同一個資源。只在正式網域載入，本機預覽與 fork 不送資料。
// 與部落格同源，共用它的同意紀錄（localStorage 的 analytics-consent）：歐洲時區的訪客要在部落格按過「接受」才載入，
// 規則同 justmaocom.github.io 的 assets/js/consent.js。
// shortcut: 這裡沒有同意橫幅，沒在部落格按過接受的歐洲訪客不會被統計；需要這些流量時把橫幅搬過來
const GA_ID = 'G-LNZMJLP1HD';
const EEA_TZ = /^(Europe\/|Atlantic\/(Azores|Canary|Faroe|Madeira|Reykjavik)$|Asia\/(Nicosia|Famagusta)$)/;
if (location.hostname === 'justmao.com'
    && (!EEA_TZ.test(Intl.DateTimeFormat().resolvedOptions().timeZone || '')
        || localStorage.getItem('analytics-consent') === 'granted')) {
    const script = document.createElement('script');
    script.async = true;
    script.src = `https://www.googletagmanager.com/gtag/js?id=${GA_ID}`;
    document.head.append(script);

    window.dataLayer = window.dataLayer || [];
    // gtag.js 只認 arguments 物件，不能改成 rest 參數
    function gtag() { dataLayer.push(arguments); }
    gtag('js', new Date());
    gtag('config', GA_ID);
}
