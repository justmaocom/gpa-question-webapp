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
